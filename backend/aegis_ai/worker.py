import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorDatabase

from aegis_ai.pipeline import AegisKnowledgePipeline

logger = logging.getLogger(__name__)


class AegisWorker:
    def __init__(self, db: AsyncIOMotorDatabase, pipeline: AegisKnowledgePipeline, poll_seconds: int = 120):
        self.db = db
        self.pipeline = pipeline
        self.poll_seconds = poll_seconds
        self._task: Optional[asyncio.Task] = None
        self._running = False

    async def start(self):
        if self._task and not self._task.done():
            return
        self._running = True
        self._task = asyncio.create_task(self.run_loop())

    async def stop(self):
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def run_loop(self):
        while self._running:
            try:
                await self.pipeline.ingest_local_knowledge()
                await self.pipeline.validate_local_knowledge()
                sync_state = await self.db.aegisia_worker_heartbeat.find_one({"worker": "repo_sync"}, {"_id": 0})
                should_sync = True
                if sync_state and sync_state.get("last_heartbeat"):
                    last_sync = datetime.fromisoformat(sync_state["last_heartbeat"])
                    should_sync = (datetime.now(timezone.utc) - last_sync).total_seconds() >= 6 * 60 * 60
                if should_sync:
                    await self.pipeline.sync_external_repositories()
                    await self.db.aegisia_worker_heartbeat.update_one(
                        {"worker": "repo_sync"},
                        {"$set": {"worker": "repo_sync", "last_heartbeat": datetime.now(timezone.utc).isoformat()}},
                        upsert=True,
                    )
                await self.pipeline.process_training_queue()
                await self.pipeline.apply_retraining_policy()
                await self.pipeline.refresh_learning_state()

                running_bots = await self.db.bots.find({"status": "running"}, {"_id": 0}).to_list(100)
                for bot in running_bots:
                    await self.pipeline.capture_market_snapshot(bot)

                await self.db.aegisia_worker_heartbeat.update_one(
                    {"worker": "main"},
                    {"$set": {
                        "worker": "main",
                        "last_heartbeat": datetime.now(timezone.utc).isoformat(),
                        "running": True,
                        "poll_seconds": self.poll_seconds,
                    }},
                    upsert=True,
                )
            except Exception as exc:
                logger.error(f"Aegis worker loop error: {exc}")
            await asyncio.sleep(self.poll_seconds)
