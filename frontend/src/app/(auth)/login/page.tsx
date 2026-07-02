'use client'

import React, { useState } from 'react'
import { useRouter } from 'next/navigation'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { motion } from 'framer-motion'
import { Eye, EyeOff, Loader2, ShieldCheck, Zap, TrendingUp, Database, Bot } from 'lucide-react'
import { toast } from 'sonner'
import { useDispatch } from 'react-redux'
import { setAccessToken, setUser } from '@/lib/store/authSlice'
import { ROLE_PERMISSIONS, getRoleLabel } from '@/lib/auth/permissions'
import type { Role } from '@/lib/auth/permissions'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

const loginSchema = z.object({
  email: z.string().email('Please enter a valid email address'),
  password: z.string().min(6, 'Password must be at least 6 characters'),
})

type LoginFormData = z.infer<typeof loginSchema>

const capabilities = [
  { icon: TrendingUp, title: 'Demand Forecasting', detail: 'AI-driven demand and replenishment planning' },
  { icon: Database, title: 'Operational Visibility', detail: 'Live inventory, supplier, and warehouse intelligence' },
  { icon: Bot, title: 'Autonomous Decisioning', detail: 'Procurement and risk agents working in sync' },
]

const normalizeRole = (value: string | undefined): Role => {
  const cleaned = (value ?? '').toLowerCase().replace(/[-\s]/g, '_')
  const allowed: Record<string, Role> = {
    super_admin: 'super_admin',
    admin: 'admin',
    procurement_manager: 'procurement_manager',
    warehouse_manager: 'warehouse_manager',
    forecast_analyst: 'forecast_analyst',
    viewer: 'viewer',
    auditor: 'auditor',
    superadmin: 'super_admin',
  }

  return allowed[cleaned] ?? 'viewer'
}

export default function LoginPage() {
  const router = useRouter()
  const dispatch = useDispatch()
  const [showPassword, setShowPassword] = useState(false)
  const [isLoading, setIsLoading] = useState(false)

  const { register, handleSubmit, setValue, formState: { errors } } = useForm<LoginFormData>({
    resolver: zodResolver(loginSchema),
  })

  const handleLogin = async (data: LoginFormData) => {
    setIsLoading(true)
    try {
      const response = await fetch(`${API}/api/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: data.email, password: data.password }),
      })

      const payload = await response.json().catch(() => ({}))

      if (!response.ok) {
        throw new Error(payload?.detail || 'Invalid email or password')
      }

      const userRole = normalizeRole(payload.user?.role)
      const mappedUser = {
        id: String(payload.user?.id ?? payload.user?.email ?? data.email),
        name: payload.user?.full_name ?? payload.user?.name ?? payload.user?.email ?? data.email,
        fullName: payload.user?.full_name ?? payload.user?.name ?? payload.user?.email ?? data.email,
        email: payload.user?.email ?? data.email,
        role: userRole,
        permissions: payload.user?.permissions ?? ROLE_PERMISSIONS[userRole],
        department: payload.user?.department ?? getRoleLabel(userRole),
        lastLogin: payload.user?.last_login ?? new Date().toISOString(),
      }

      dispatch(setUser(mappedUser))
      dispatch(setAccessToken(payload.access_token))
      toast.success(`Welcome back, ${mappedUser.name}!`)
      router.push('/')
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Login failed. Please try again.')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex" style={{ background: '#0A0F1E' }}>
      {/* ── Left Panel ── */}
      <motion.div
        initial={{ x: -60, opacity: 0 }}
        animate={{ x: 0, opacity: 1 }}
        transition={{ duration: 0.6, ease: 'easeOut' }}
        className="hidden lg:flex flex-col justify-between w-[52%] p-12 relative overflow-hidden"
        style={{
          background: 'linear-gradient(145deg, #0D1526 0%, #0A0F1E 60%, #0D1A2E 100%)',
        }}
      >
        {/* Background decoration */}
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          <div
            className="absolute -top-32 -left-32 w-96 h-96 rounded-full opacity-10"
            style={{ background: 'radial-gradient(circle, #3B8EE8 0%, transparent 70%)' }}
          />
          <div
            className="absolute bottom-24 right-0 w-80 h-80 rounded-full opacity-8"
            style={{ background: 'radial-gradient(circle, #00D4AA 0%, transparent 70%)' }}
          />
          {/* Grid lines */}
          <svg className="absolute inset-0 w-full h-full opacity-5" xmlns="http://www.w3.org/2000/svg">
            <defs>
              <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
                <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#3B8EE8" strokeWidth="0.5" />
              </pattern>
            </defs>
            <rect width="100%" height="100%" fill="url(#grid)" />
          </svg>
        </div>

        {/* Logo */}
        <div className="relative z-10">
          <div className="flex items-center gap-3">
            <div
              className="w-10 h-10 rounded-xl flex items-center justify-center"
              style={{ background: 'linear-gradient(135deg, #3B8EE8 0%, #00D4AA 100%)' }}
            >
              <svg width="22" height="22" viewBox="0 0 22 22" fill="none">
                <path d="M11 2L19 7V15L11 20L3 15V7L11 2Z" stroke="white" strokeWidth="1.5" fill="none" />
                <path d="M11 6L16 9V13L11 16L6 13V9L11 6Z" fill="white" fillOpacity="0.4" />
                <circle cx="11" cy="11" r="2" fill="white" />
              </svg>
            </div>
            <div>
              <span className="text-xl font-bold text-white tracking-tight">SupplySense</span>
              <div className="text-xs text-blue-400 font-mono tracking-widest uppercase">AI Supply Chain OS</div>
            </div>
          </div>
        </div>

        {/* Main copy */}
        <div className="relative z-10 space-y-6">
          <motion.h1
            initial={{ y: 20, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            transition={{ delay: 0.3, duration: 0.6 }}
            className="text-4xl font-bold leading-tight"
            style={{ color: '#F1F5F9' }}
          >
            The Intelligence Layer for
            <br />
            <span style={{ background: 'linear-gradient(135deg, #3B8EE8 0%, #00D4AA 100%)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
              Modern Supply Chains
            </span>
          </motion.h1>

          <motion.p
            initial={{ y: 20, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            transition={{ delay: 0.4, duration: 0.6 }}
            className="text-base leading-relaxed"
            style={{ color: '#94A3B8' }}
          >
            8 specialized AI agents working 24/7 to optimize your demand forecasts,
            inventory positions, procurement decisions, and supplier relationships — all in one unified platform.
          </motion.p>

          <div className="space-y-4 mt-8">
            <div className="text-sm font-semibold uppercase tracking-wider" style={{ color: '#94A3B8' }}>
              SupplySense Capabilities
            </div>
            {capabilities.map((card, i) => (
              <motion.div
                key={card.title}
                initial={{ x: -20, opacity: 0 }}
                animate={{ x: 0, opacity: 1 }}
                transition={{ delay: 0.5 + i * 0.1, duration: 0.5 }}
                className="flex items-center gap-4 p-4 rounded-xl"
                style={{
                  background: 'rgba(17,24,39,0.6)',
                  border: '1px solid rgba(59,142,232,0.12)',
                  backdropFilter: 'blur(8px)',
                }}
              >
                <div
                  className="w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0"
                  style={{ background: 'rgba(59,142,232,0.12)', border: '1px solid rgba(59,142,232,0.2)' }}
                >
                  <card.icon size={18} style={{ color: '#3B8EE8' }} />
                </div>
                <div>
                  <div className="text-base font-bold text-white">{card.title}</div>
                  <div className="text-sm" style={{ color: '#64748B' }}>{card.detail}</div>
                </div>
              </motion.div>
            ))}
          </div>
        </div>

        {/* Bottom label */}
        <div className="relative z-10 flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-green-400 animate-pulse" />
          <span className="text-sm" style={{ color: '#64748B' }}>
            All 8 AI agents operational · Updated just now
          </span>
        </div>
      </motion.div>

      {/* ── Right Panel (Login Form) ── */}
      <motion.div
        initial={{ x: 60, opacity: 0 }}
        animate={{ x: 0, opacity: 1 }}
        transition={{ duration: 0.6, ease: 'easeOut' }}
        className="flex-1 flex items-center justify-center p-8"
        style={{ background: '#0A0F1E' }}
      >
        <div className="w-full max-w-md space-y-6">
          {/* Mobile logo */}
          <div className="flex items-center gap-3 lg:hidden mb-8">
            <div
              className="w-9 h-9 rounded-xl flex items-center justify-center"
              style={{ background: 'linear-gradient(135deg, #3B8EE8 0%, #00D4AA 100%)' }}
            >
              <svg width="18" height="18" viewBox="0 0 22 22" fill="none">
                <path d="M11 2L19 7V15L11 20L3 15V7L11 2Z" stroke="white" strokeWidth="1.5" fill="none" />
                <circle cx="11" cy="11" r="2" fill="white" />
              </svg>
            </div>
            <span className="text-lg font-bold text-white">SupplySense</span>
          </div>

          <div>
            <h2 className="text-2xl font-bold text-white">Welcome back</h2>
            <p className="mt-1 text-sm" style={{ color: '#64748B' }}>
              Sign in to your SupplySense workspace
            </p>
          </div>

          <div className="relative flex items-center">
            <div className="flex-1 h-px" style={{ background: '#1E2D45' }} />
            <span className="px-3 text-xs" style={{ color: '#64748B' }}>or continue with email</span>
            <div className="flex-1 h-px" style={{ background: '#1E2D45' }} />
          </div>

          {/* Login Form */}
          <form onSubmit={handleSubmit(handleLogin)} className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1.5" style={{ color: '#94A3B8' }}>
                Email address
              </label>
              <input
                {...register('email')}
                type="email"
                placeholder="you@company.com"
                className="w-full px-4 py-2.5 rounded-xl text-sm transition-all duration-200 focus:outline-none"
                style={{
                  background: 'rgba(28,37,55,0.8)',
                  border: errors.email ? '1px solid #EF4444' : '1px solid rgba(59,142,232,0.2)',
                  color: '#F1F5F9',
                }}
              />
              {errors.email && (
                <p className="mt-1 text-xs text-red-400">{errors.email.message}</p>
              )}
            </div>

            <div>
              <label className="block text-sm font-medium mb-1.5" style={{ color: '#94A3B8' }}>
                Password
              </label>
              <div className="relative">
                <input
                  {...register('password')}
                  type={showPassword ? 'text' : 'password'}
                  placeholder="••••••••"
                  className="w-full px-4 py-2.5 pr-12 rounded-xl text-sm transition-all duration-200 focus:outline-none"
                  style={{
                    background: 'rgba(28,37,55,0.8)',
                    border: errors.password ? '1px solid #EF4444' : '1px solid rgba(59,142,232,0.2)',
                    color: '#F1F5F9',
                  }}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 p-1"
                  style={{ color: '#64748B' }}
                >
                  {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
              {errors.password && (
                <p className="mt-1 text-xs text-red-400">{errors.password.message}</p>
              )}
            </div>

            <div className="flex items-center justify-between">
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" className="rounded" style={{ accentColor: '#3B8EE8' }} />
                <span className="text-sm" style={{ color: '#64748B' }}>Remember me</span>
              </label>
              <button type="button" className="text-sm" style={{ color: '#3B8EE8' }}>
                Forgot password?
              </button>
            </div>

            <motion.button
              type="submit"
              disabled={isLoading}
              whileHover={{ scale: 1.01 }}
              whileTap={{ scale: 0.99 }}
              className="w-full py-2.5 rounded-xl font-semibold text-sm flex items-center justify-center gap-2 transition-all duration-200"
              style={{
                background: 'linear-gradient(135deg, #3B8EE8 0%, #2563EB 100%)',
                color: 'white',
                opacity: isLoading ? 0.7 : 1,
              }}
            >
              {isLoading ? (
                <><Loader2 size={16} className="animate-spin" /> Signing in…</>
              ) : (
                'Sign in'
              )}
            </motion.button>
          </form>

          <div className="rounded-xl border p-4" style={{ background: 'rgba(17,24,39,0.78)', borderColor: 'rgba(59,142,232,0.2)' }}>
            <p className="text-xs font-medium uppercase tracking-wider mb-3" style={{ color: '#64748B' }}>
              SupplySense Capabilities
            </p>
            <div className="space-y-3">
              {capabilities.map((capability) => (
                <div key={capability.title} className="flex items-start gap-3">
                  <div className="mt-0.5 rounded-lg p-1.5" style={{ background: 'rgba(59,142,232,0.12)' }}>
                    <capability.icon size={14} style={{ color: '#3B8EE8' }} />
                  </div>
                  <div>
                    <div className="text-sm font-semibold text-white">{capability.title}</div>
                    <div className="text-xs" style={{ color: '#64748B' }}>{capability.detail}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </motion.div>
    </div>
  )
}
