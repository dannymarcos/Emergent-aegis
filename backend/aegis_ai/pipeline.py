import hashlib
import json
import logging
import base64
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional
from urllib.request import Request, urlopen

from motor.motor_asyncio import AsyncIOMotorDatabase

from encryption import decrypt_data
from exchange_service import ExchangeService
from aegis_ai.predictor import AegisPredictor
from aegis_ai.rl_trainer import AegisRLTrainer

logger = logging.getLogger(__name__)


class AegisKnowledgePipeline:
    def __init__(self, db: AsyncIOMotorDatabase, exchange_service: Optional[ExchangeService] = None):
        self.db = db
        self.exchange_service = exchange_service or ExchangeService()
        self.predictor = AegisPredictor(db)
        self.rl_trainer = AegisRLTrainer()
        self.data_dir = Path(__file__).resolve().parent / "data"
        self.repo_cache_dir = Path(__file__).resolve().parent / "repo_cache"
        self.repo_cache_dir.mkdir(parents=True, exist_ok=True)

    def _dataset_paths(self) -> List[Path]:
        return sorted(self.data_dir.glob("*.json"))

    def _file_hash(self, path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def _parse_github_repo(self, url: str):
        repo_path = url.replace("https://github.com/", "").strip("/")
        owner, repo = repo_path.split("/", 1)
        return owner, repo

    async def ingest_local_knowledge(self) -> Dict:
        ingested = []
        timestamp = datetime.now(timezone.utc).isoformat()
        for path in self._dataset_paths():
            content = json.loads(path.read_text())
            version_hash = self._file_hash(path)
            doc = {
                "dataset": path.name,
                "version_hash": version_hash,
                "content": content,
                "updated_at": timestamp,
                "record_count": len(next(iter([v for k, v in content.items() if isinstance(v, list)]), [])),
            }
            await self.db.aegisia_knowledge_versions.update_one(
                {"dataset": path.name, "version_hash": version_hash},
                {"$set": doc},
                upsert=True,
            )
            await self.db.aegisia_pipeline_jobs.insert_one({
                "job_type": "ingest",
                "dataset": path.name,
                "version_hash": version_hash,
                "status": "completed",
                "created_at": timestamp,
            })
            ingested.append({"dataset": path.name, "version_hash": version_hash})
        return {"status": "completed", "ingested": ingested, "timestamp": timestamp}

    async def validate_local_knowledge(self) -> Dict:
        timestamp = datetime.now(timezone.utc).isoformat()
        results = []
        for path in self._dataset_paths():
            content = json.loads(path.read_text())
            top_lists = {k: v for k, v in content.items() if isinstance(v, list)}
            record_count = len(next(iter(top_lists.values()), []))
            results.append({
                "dataset": path.name,
                "record_count": record_count,
                "keys": list(content.keys()),
                "valid": record_count > 0,
            })
        await self.db.aegisia_pipeline_jobs.insert_one({
            "job_type": "validate",
            "status": "completed",
            "results": results,
            "created_at": timestamp,
        })
        return {"status": "completed", "results": results, "timestamp": timestamp}

    async def sync_external_repositories(self) -> Dict:
        timestamp = datetime.now(timezone.utc).isoformat()
        source_path = self.data_dir / "source_repositories.json"
        if not source_path.exists():
            return {"status": "skipped", "reason": "source_repositories.json not found"}

        repositories = json.loads(source_path.read_text()).get("repositories", [])
        synced = []
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "AegisIA-Pipeline"}

        for repo in repositories:
            owner, name = self._parse_github_repo(repo["url"])
            repo_api = f"https://api.github.com/repos/{owner}/{name}"
            readme_api = f"{repo_api}/readme"
            try:
                repo_meta = json.loads(urlopen(Request(repo_api, headers=headers), timeout=20).read().decode("utf-8"))
                readme_meta = json.loads(urlopen(Request(readme_api, headers=headers), timeout=20).read().decode("utf-8"))
                readme_content = readme_meta.get("content", "")
                if readme_meta.get("encoding") == "base64" and readme_content:
                    try:
                        readme_content = base64.b64decode(readme_content).decode("utf-8", errors="ignore")
                    except Exception:
                        pass

                cache_doc = {
                    "name": repo["name"],
                    "url": repo["url"],
                    "type": repo.get("type"),
                    "focus": repo.get("focus", []),
                    "learn_objectives": repo.get("learn_objectives", []),
                    "description": repo_meta.get("description"),
                    "default_branch": repo_meta.get("default_branch"),
                    "stars": repo_meta.get("stargazers_count"),
                    "topics": repo_meta.get("topics", []),
                    "readme_sha": readme_meta.get("sha"),
                    "readme_download_url": readme_meta.get("download_url"),
                    "readme_excerpt": readme_content[:4000],
                    "synced_at": timestamp,
                }
                cache_path = self.repo_cache_dir / f"{repo['name'].replace(' ', '_').lower()}.json"
                cache_path.write_text(json.dumps(cache_doc, indent=2, ensure_ascii=False) + "\n")
                await self.db.aegisia_external_repo_cache.update_one(
                    {"name": repo["name"]},
                    {"$set": cache_doc},
                    upsert=True,
                )
                synced.append({"name": repo["name"], "cache_file": str(cache_path.relative_to(self.repo_cache_dir.parent))})
            except Exception as exc:
                logger.error(f"Failed to sync external repository {repo['name']}: {exc}")

        await self.db.aegisia_pipeline_jobs.insert_one({
            "job_type": "sync_external_repositories",
            "status": "completed",
            "synced": synced,
            "created_at": timestamp,
        })
        return {"status": "completed", "synced": synced, "timestamp": timestamp}

    async def _get_exchange_for_user(self, user_id: str, exchange_id: str):
        key_doc = await self.db.exchange_api_keys.find_one({
            "user_id": user_id,
            "exchange_id": exchange_id,
            "is_connected": True,
        }, {"_id": 0})
        if not key_doc:
            return None, None
        exchange = await self.exchange_service.initialize_exchange(
            exchange_id,
            key_doc["api_key"],
            decrypt_data(key_doc["api_secret_encrypted"]),
            decrypt_data(key_doc["api_passphrase_encrypted"]) if key_doc.get("api_passphrase_encrypted") else None,
            key_doc.get("testnet", False),
        )
        return exchange, key_doc

    def _simple_backtest(self, ohlcv: List[List[float]]) -> Dict:
        closes = [float(c[4]) for c in ohlcv if len(c) >= 5]
        if len(closes) < 60:
            return {"status": "insufficient_data", "trades": 0, "pnl_pct": 0.0, "max_drawdown_pct": 0.0}

        def ema(values, period):
            multiplier = 2 / (period + 1)
            current = sum(values[:period]) / period
            for price in values[period:]:
                current = ((price - current) * multiplier) + current
            return current

        position = None
        entry = 0.0
        equity = 1.0
        peak = 1.0
        max_dd = 0.0
        wins = 0
        trades = 0

        for idx in range(50, len(closes)):
            window = closes[: idx + 1]
            ema20 = ema(window, 20)
            ema50 = ema(window, 50)
            price = closes[idx]
            bullish = ema20 > ema50
            if bullish and position is None:
                position = "long"
                entry = price
            elif not bullish and position == "long":
                pnl = (price - entry) / entry
                equity *= 1 + pnl
                trades += 1
                if pnl > 0:
                    wins += 1
                position = None
                peak = max(peak, equity)
                drawdown = (peak - equity) / peak if peak else 0
                max_dd = max(max_dd, drawdown)

        if position == "long":
            pnl = (closes[-1] - entry) / entry
            equity *= 1 + pnl
            trades += 1
            if pnl > 0:
                wins += 1
            peak = max(peak, equity)
            drawdown = (peak - equity) / peak if peak else 0
            max_dd = max(max_dd, drawdown)

        return {
            "status": "completed",
            "trades": trades,
            "win_rate_pct": round((wins / trades) * 100, 2) if trades else 0.0,
            "pnl_pct": round((equity - 1) * 100, 2),
            "max_drawdown_pct": round(max_dd * 100, 2),
            "strategy": "ema20_ema50_crossover_baseline",
        }

    async def run_backtest_for_bot(self, bot_doc: Dict) -> Dict:
        timestamp = datetime.now(timezone.utc).isoformat()
        exchange, _ = await self._get_exchange_for_user(bot_doc["user_id"], bot_doc["exchange_id"])
        if not exchange:
            result = {"status": "skipped_no_exchange", "bot_id": bot_doc["bot_id"]}
        else:
            ohlcv = await self.exchange_service.get_ohlcv(exchange, bot_doc["symbol"], timeframe="1h", limit=240)
            result = self._simple_backtest(ohlcv)
            result.update({
                "bot_id": bot_doc["bot_id"],
                "symbol": bot_doc["symbol"],
                "exchange_id": bot_doc["exchange_id"],
                "evaluated_at": timestamp,
            })
        await self.db.aegisia_backtests.insert_one(result)
        return result

    async def capture_market_snapshot(self, bot_doc: Dict) -> Dict:
        timestamp = datetime.now(timezone.utc).isoformat()
        exchange, _ = await self._get_exchange_for_user(bot_doc["user_id"], bot_doc["exchange_id"])
        if not exchange:
            snapshot = {
                "bot_id": bot_doc["bot_id"],
                "status": "skipped_no_exchange",
                "captured_at": timestamp,
            }
        else:
            ticker = await self.exchange_service.get_ticker(exchange, bot_doc["symbol"])
            ohlcv = await self.exchange_service.get_ohlcv(exchange, bot_doc["symbol"], timeframe="1h", limit=50)
            snapshot = {
                "bot_id": bot_doc["bot_id"],
                "user_id": bot_doc["user_id"],
                "exchange_id": bot_doc["exchange_id"],
                "symbol": bot_doc["symbol"],
                "last_price": ticker.get("last"),
                "ohlcv_points": len(ohlcv),
                "captured_at": timestamp,
            }
        await self.db.aegisia_market_history.insert_one(snapshot)
        return snapshot

    async def process_training_queue(self) -> Dict:
        queued = await self.db.bot_training_jobs.find({"status": "queued"}, {"_id": 0}).to_list(50)
        processed = []
        for job in queued:
            await self.db.bot_training_jobs.update_one(
                {"job_id": job["job_id"]},
                {"$set": {"status": "running", "started_at": datetime.now(timezone.utc).isoformat()}},
            )
            if job.get("scope") == "single_bot_quant" and job.get("bot_id"):
                bots = await self.db.bots.find({"bot_id": job["bot_id"]}, {"_id": 0}).to_list(1)
            else:
                bots = await self.db.bots.find({}, {"_id": 0}).to_list(100)
            results = []
            for bot in bots:
                results.append(await self.run_backtest_for_bot(bot))
                results.append(await self.run_quant_training_for_bot(bot))
            await self.db.bot_training_jobs.update_one(
                {"job_id": job["job_id"]},
                {"$set": {
                    "status": "completed",
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "results": results,
                }},
            )
            processed.append(job["job_id"])
        return {"processed_jobs": processed}

    async def refresh_learning_state(self) -> Dict:
        return await self.predictor.refresh_learning_state()

    async def run_quant_training_for_bot(self, bot_doc: Dict) -> Dict:
        """
        Quant training with walk-forward and out-of-sample validation.
        Persists learned parameters per user/exchange/symbol/timeframe.
        """
        timestamp = datetime.now(timezone.utc).isoformat()
        exchange, _ = await self._get_exchange_for_user(bot_doc["user_id"], bot_doc["exchange_id"])
        if not exchange:
            result = {
                "status": "skipped_no_exchange",
                "bot_id": bot_doc["bot_id"],
                "evaluated_at": timestamp,
            }
            await self.db.aegisia_quant_training.insert_one(result)
            return result

        ohlcv = await self.exchange_service.get_ohlcv(
            exchange,
            bot_doc["symbol"],
            timeframe=bot_doc.get("timeframe", "1h"),
            limit=max(int(bot_doc.get("history_limit") or 120), 400),
        )
        closes = [float(c[4]) for c in ohlcv if len(c) >= 5]
        training_result = self.rl_trainer.train_with_walk_forward(
            closes=closes,
            exchange_id=bot_doc["exchange_id"],
            symbol=bot_doc["symbol"],
            timeframe=bot_doc.get("timeframe", "1h"),
        )

        baseline = closes[:-120] if len(closes) > 180 else closes[: len(closes) // 2]
        recent = closes[-120:] if len(closes) > 120 else closes[len(closes) // 2 :]
        drift = self.rl_trainer.compute_drift(baseline, recent)

        doc = {
            "bot_id": bot_doc["bot_id"],
            "user_id": bot_doc["user_id"],
            "exchange_id": bot_doc["exchange_id"],
            "symbol": bot_doc["symbol"],
            "timeframe": bot_doc.get("timeframe", "1h"),
            "history_points": len(closes),
            "status": training_result.status,
            "algorithm": training_result.algorithm,
            "best_params": training_result.best_params,
            "in_sample_reward": training_result.in_sample_reward,
            "out_sample_reward": training_result.out_sample_reward,
            "out_sample_win_rate": training_result.out_sample_win_rate,
            "drift": drift,
            "evaluated_at": timestamp,
        }
        await self.db.aegisia_quant_training.insert_one(doc)

        await self.db.bot_learned_params.update_one(
            {
                "user_id": bot_doc["user_id"],
                "exchange_id": bot_doc["exchange_id"],
                "symbol": bot_doc["symbol"],
                "timeframe": bot_doc.get("timeframe", "1h"),
            },
            {"$set": {**doc, "updated_at": timestamp}},
            upsert=True,
        )
        return doc

    async def apply_retraining_policy(self) -> Dict:
        """
        Formal retraining policy:
        - trigger if drift is high
        - trigger if out-of-sample reward <= 0
        - trigger if no recent quant training exists
        """
        bots = await self.db.bots.find({"status": "running"}, {"_id": 0}).to_list(500)
        queued = []
        for bot in bots:
            latest = await self.db.aegisia_quant_training.find(
                {"bot_id": bot["bot_id"]},
                {"_id": 0}
            ).sort("evaluated_at", -1).limit(1).to_list(1)
            latest_doc = latest[0] if latest else None

            should_queue = False
            reason = ""
            if not latest_doc:
                should_queue = True
                reason = "missing_quant_training"
            else:
                drift = (latest_doc.get("drift") or {}).get("trigger_retrain", False)
                oos = float(latest_doc.get("out_sample_reward") or 0.0)
                if drift:
                    should_queue = True
                    reason = "drift_trigger"
                elif oos <= 0:
                    should_queue = True
                    reason = "non_positive_out_sample_reward"

            if should_queue:
                job_id = f"quant_{bot['bot_id']}_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"
                await self.db.bot_training_jobs.insert_one({
                    "job_id": job_id,
                    "triggered_by": "retraining_policy",
                    "scope": "single_bot_quant",
                    "bot_id": bot["bot_id"],
                    "status": "queued",
                    "reason": reason,
                    "requested_at": datetime.now(timezone.utc).isoformat(),
                })
                queued.append({"bot_id": bot["bot_id"], "reason": reason, "job_id": job_id})
        return {"queued": queued, "count": len(queued)}

    async def get_pipeline_status(self) -> Dict:
        latest_jobs = await self.db.aegisia_pipeline_jobs.find({}, {"_id": 0}).sort("created_at", -1).limit(10).to_list(10)
        queued_training = await self.db.bot_training_jobs.count_documents({"status": "queued"})
        running_bots = await self.db.bots.count_documents({"status": "running"})
        return {
            "latest_jobs": latest_jobs,
            "queued_training_jobs": queued_training,
            "running_bots": running_bots,
            "datasets": [path.name for path in self._dataset_paths()],
        }
