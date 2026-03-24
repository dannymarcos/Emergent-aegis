import React, { useMemo, useState } from 'react';
import { useNavigate, Link, useSearchParams } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { toast } from 'sonner';
import axios from 'axios';

const Register = () => {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const { register } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const referralCode = useMemo(() => searchParams.get('ref') || '', [searchParams]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      await register(email, password, name, referralCode || null);
      toast.success('Registration successful!');
      
      // Check if user is admin
      const response = await axios.get(`${process.env.REACT_APP_BACKEND_URL}/api/auth/me`, { withCredentials: true });
      if (response.data.role === 'admin') {
        navigate('/admin');
      } else {
        navigate('/dashboard');
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Registration failed');
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleLogin = () => {
    // REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
    const redirectUrl = window.location.origin + '/dashboard';
    window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#0A0A0A] p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-[#00D4FF] mb-2">AEGIS IA</h1>
          <p className="text-[#A1A1AA]">Multi-Exchange Trading Platform</p>
        </div>

        <div className="bg-[#121212] border border-[#27272A] rounded-sm p-8">
          <h2 className="text-2xl font-bold text-white mb-6">Create Account</h2>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <Label htmlFor="name">Name</Label>
              <Input
                id="name"
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
                data-testid="register-name-input"
                className="mt-1"
              />
            </div>

            <div>
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                data-testid="register-email-input"
                className="mt-1"
              />
            </div>

            <div>
              <Label htmlFor="password">Password</Label>
              <Input
                id="password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                minLength={6}
                data-testid="register-password-input"
                className="mt-1"
              />
            </div>

            <div>
              <Label htmlFor="referral">Referral Code</Label>
              <Input
                id="referral"
                type="text"
                value={referralCode}
                readOnly
                data-testid="register-referral-input"
                className="mt-1"
                placeholder="Optional referral code"
              />
            </div>

            <Button
              type="submit"
              disabled={loading}
              data-testid="register-submit-button"
              className="w-full bg-[#00D4FF] text-black hover:bg-[#33DDFF] font-bold uppercase tracking-wider text-xs px-6 py-3 rounded-sm shadow-[0_0_15px_rgba(0,212,255,0.3)] transition-all"
            >
              {loading ? 'Creating...' : 'Create Account'}
            </Button>
          </form>

          <div className="relative my-6">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-[#27272A]"></div>
            </div>
            <div className="relative flex justify-center text-xs uppercase">
              <span className="bg-[#121212] px-2 text-[#A1A1AA]">Or continue with</span>
            </div>
          </div>

          <Button
            onClick={handleGoogleLogin}
            data-testid="google-register-button"
            className="w-full bg-[#1E1E1E] text-white border border-[#27272A] hover:border-[#00D4FF] hover:text-[#00D4FF] uppercase tracking-wider text-xs px-6 py-3 rounded-sm transition-all"
          >
            Sign up with Google
          </Button>

          <p className="text-center text-sm text-[#A1A1AA] mt-6">
            Already have an account?{' '}
            <Link to="/login" className="text-[#00D4FF] hover:underline">
              Login
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};

export default Register;
