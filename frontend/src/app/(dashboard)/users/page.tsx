'use client'

import React, { useEffect, useMemo, useState } from 'react'
import { useSelector } from 'react-redux'
import { selectUser, selectAccessToken, type AuthUser } from '@/lib/store/authSlice'
import { getRoleLabel } from '@/lib/auth/permissions'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

type UserRow = {
  id: number
  email: string
  full_name: string
  role: string
  is_active: boolean
  created_at?: string
  last_login?: string
  protected?: boolean
}

const allowedRoles = [
  'super_admin',
  'admin',
  'procurement_manager',
  'warehouse_manager',
  'forecast_analyst',
  'viewer',
  'auditor',
] as const

export default function UsersPage() {
  const user = useSelector(selectUser)
  const token = useSelector(selectAccessToken)
  const [users, setUsers] = useState<UserRow[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [showModal, setShowModal] = useState(false)
  const [showEditModal, setShowEditModal] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [savingEdit, setSavingEdit] = useState(false)
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    role: 'viewer',
    is_active: true,
  })
  const [editRow, setEditRow] = useState<UserRow | null>(null)
  const [editForm, setEditForm] = useState({
    full_name: '',
    email: '',
    password: '',
    role: 'viewer',
    is_active: true,
  })

  const canManageUsers = useMemo(() => {
    const role = user?.role as string | undefined
    return role === 'super_admin' || role === 'admin'
  }, [user])

  const visibleRoles = useMemo(() => {
    if (user?.role === 'super_admin') return allowedRoles
    return allowedRoles.filter((role) => role !== 'super_admin')
  }, [user])

  const fetchUsers = async () => {
    if (!token) return
    setLoading(true)
    try {
      const response = await fetch(`${API}/api/auth/users`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      })

      if (!response.ok) {
        throw new Error('Forbidden')
      }

      const data = await response.json()
      setUsers(data)
      setError('')
    } catch {
      setError('Unable to load users.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (!token || !canManageUsers) {
      setLoading(false)
      return
    }
    fetchUsers()
  }, [token, canManageUsers])

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!token) return

    setSubmitting(true)
    try {
      const body = {
        full_name: form.full_name,
        email: form.email,
        password: form.password,
        role: form.role,
        is_active: form.is_active,
      }

      const response = await fetch(`${API}/api/auth/users`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(body),
      })

      const payload = await response.json().catch(() => ({}))
      if (!response.ok) {
        throw new Error(payload?.detail || 'Unable to create user')
      }

      setForm({ full_name: '', email: '', password: '', role: 'viewer', is_active: true })
      setShowModal(false)
      await fetchUsers()
    } catch (err: any) {
      setError(err.message || 'Unable to create user')
    } finally {
      setSubmitting(false)
    }
  }

  const handleToggleActive = async (row: UserRow) => {
    if (!token || row.protected) return
    try {
      const response = await fetch(`${API}/api/auth/users/${row.id}`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ is_active: !row.is_active }),
      })

      if (!response.ok) {
        const payload = await response.json().catch(() => ({}))
        throw new Error(payload?.detail || 'Unable to update user')
      }

      await fetchUsers()
    } catch (err: any) {
      setError(err.message || 'Unable to update user')
    }
  }

  const openEditModal = (row: UserRow) => {
    setEditRow(row)
    setEditForm({
      full_name: row.full_name,
      email: row.email,
      password: '',
      role: row.role || 'viewer',
      is_active: row.is_active,
    })
    setShowEditModal(true)
  }

  const handleEditUser = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!token || !editRow) return

    setSavingEdit(true)
    try {
      const payload: Record<string, any> = {
        full_name: editForm.full_name,
        email: editForm.email,
        role: editForm.role,
        is_active: editForm.is_active,
      }
      if (editForm.password.trim()) {
        payload.password = editForm.password
      }

      const response = await fetch(`${API}/api/auth/users/${editRow.id}`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
      })

      const result = await response.json().catch(() => ({}))
      if (!response.ok) {
        throw new Error(result?.detail || 'Unable to update user')
      }

      setShowEditModal(false)
      setEditRow(null)
      setError('')
      await fetchUsers()
    } catch (err: any) {
      setError(err.message || 'Unable to update user')
    } finally {
      setSavingEdit(false)
    }
  }

  if (!user || !canManageUsers) {
    return (
      <div style={{ minHeight: '100vh', background: '#0A0F1E', color: '#F1F5F9', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        Access denied.
      </div>
    )
  }

  return (
    <div style={{ minHeight: '100vh', background: '#0A0F1E', padding: '24px 28px', color: '#F1F5F9' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <div>
          <h1 style={{ margin: 0, fontSize: 30, fontWeight: 700 }}>User Management</h1>
          <p style={{ margin: '6px 0 0', color: '#94A3B8' }}>Manage access across SupplySense roles and user status.</p>
        </div>
        <button
          type="button"
          onClick={() => setShowModal(true)}
          style={{
            background: 'linear-gradient(135deg, #3B8EE8 0%, #2563EB 100%)',
            border: 'none',
            borderRadius: 10,
            color: 'white',
            padding: '10px 16px',
            fontWeight: 700,
            cursor: 'pointer',
          }}
        >
          + Add User
        </button>
      </div>

      {error && (
        <div style={{ marginBottom: 18, background: 'rgba(239,68,68,0.08)', border: '1px solid rgba(239,68,68,0.3)', padding: 14, borderRadius: 10, color: '#FCA5A5' }}>
          {error}
        </div>
      )}

      <div style={{ background: 'rgba(17,24,39,0.9)', border: '1px solid #1E2D45', borderRadius: 16, overflow: 'hidden' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead style={{ background: 'rgba(28,37,55,0.9)' }}>
            <tr>
              <th style={{ textAlign: 'left', padding: '14px 18px', color: '#94A3B8', fontSize: 12, letterSpacing: '0.08em', textTransform: 'uppercase' }}>Name</th>
              <th style={{ textAlign: 'left', padding: '14px 18px', color: '#94A3B8', fontSize: 12, letterSpacing: '0.08em', textTransform: 'uppercase' }}>Email</th>
              <th style={{ textAlign: 'left', padding: '14px 18px', color: '#94A3B8', fontSize: 12, letterSpacing: '0.08em', textTransform: 'uppercase' }}>Role</th>
              <th style={{ textAlign: 'left', padding: '14px 18px', color: '#94A3B8', fontSize: 12, letterSpacing: '0.08em', textTransform: 'uppercase' }}>Status</th>
              <th style={{ textAlign: 'left', padding: '14px 18px', color: '#94A3B8', fontSize: 12, letterSpacing: '0.08em', textTransform: 'uppercase' }}>Created</th>
              <th style={{ textAlign: 'left', padding: '14px 18px', color: '#94A3B8', fontSize: 12, letterSpacing: '0.08em', textTransform: 'uppercase' }}>Action</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={6} style={{ padding: 20, color: '#94A3B8' }}>Loading users…</td>
              </tr>
            ) : users.length === 0 ? (
              <tr>
                <td colSpan={6} style={{ padding: 20, color: '#94A3B8' }}>No users found.</td>
              </tr>
            ) : (
              users.map((row) => (
                <tr key={row.id} style={{ borderTop: '1px solid #1E2D45' }}>
                  <td style={{ padding: '14px 18px', color: '#F1F5F9' }}>{row.full_name}</td>
                  <td style={{ padding: '14px 18px', color: '#CBD5E1' }}>{row.email}</td>
                  <td style={{ padding: '14px 18px', color: '#CBD5E1' }}>{getRoleLabel(row.role as any)}</td>
                  <td style={{ padding: '14px 18px' }}>
                    <span style={{
                      display: 'inline-block',
                      background: row.is_active ? 'rgba(16,185,129,0.12)' : 'rgba(245,158,11,0.12)',
                      color: row.is_active ? '#86EFAC' : '#FCD34D',
                      border: `1px solid ${row.is_active ? 'rgba(16,185,129,0.35)' : 'rgba(245,158,11,0.35)'}`,
                      borderRadius: 999,
                      padding: '4px 10px',
                      fontSize: 12,
                      fontWeight: 700,
                    }}>
                      {row.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                  <td style={{ padding: '14px 18px', color: '#CBD5E1' }}>{row.created_at ? new Date(row.created_at).toLocaleDateString() : '—'}</td>
                  <td style={{ padding: '14px 18px', display: 'flex', gap: 10, flexWrap: 'wrap' }}>
                    <button
                      type="button"
                      onClick={() => openEditModal(row)}
                      style={{
                        background: 'rgba(59,142,232,0.12)',
                        color: '#93C5FD',
                        border: '1px solid rgba(96,165,250,0.3)',
                        borderRadius: 8,
                        padding: '7px 11px',
                        cursor: 'pointer',
                        fontWeight: 600,
                      }}
                    >
                      Edit
                    </button>

                    {!row.protected && (
                      <button
                        type="button"
                        onClick={() => handleToggleActive(row)}
                        style={{
                          background: row.is_active ? 'rgba(245,158,11,0.12)' : 'rgba(16,185,129,0.12)',
                          color: row.is_active ? '#FCD34D' : '#86EFAC',
                          border: '1px solid rgba(148,163,184,0.2)',
                          borderRadius: 8,
                          padding: '7px 11px',
                          cursor: 'pointer',
                          fontWeight: 600,
                        }}
                      >
                        {row.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    )}

                    {row.protected && (
                      <span style={{ display: 'inline-block', color: '#FCD34D', fontWeight: 700, fontSize: 12, padding: '7px 10px' }}>
                        Protected
                      </span>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {showEditModal && editRow && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(2,6,23,0.7)', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 20 }}>
          <div style={{ width: '100%', maxWidth: 520, background: '#111827', border: '1px solid #1E2D45', borderRadius: 18, padding: 24 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18 }}>
              <h2 style={{ margin: 0, fontSize: 24, color: '#F1F5F9' }}>Edit User</h2>
              <button type="button" onClick={() => setShowEditModal(false)} style={{ background: 'transparent', color: '#94A3B8', border: 'none', fontSize: 24, cursor: 'pointer' }}>×</button>
            </div>

            <form onSubmit={handleEditUser} style={{ display: 'grid', gap: 16 }}>
              <div>
                <label style={{ display: 'block', marginBottom: 8, color: '#CBD5E1' }}>Full Name</label>
                <input
                  required
                  value={editForm.full_name}
                  onChange={(e) => setEditForm({ ...editForm, full_name: e.target.value })}
                  style={{ width: '100%', background: '#0B1220', border: '1px solid #1E2D45', borderRadius: 10, color: '#F1F5F9', padding: '10px 12px' }}
                />
              </div>

              <div>
                <label style={{ display: 'block', marginBottom: 8, color: '#CBD5E1' }}>Email</label>
                <input
                  required
                  type="email"
                  value={editForm.email}
                  onChange={(e) => setEditForm({ ...editForm, email: e.target.value })}
                  style={{ width: '100%', background: '#0B1220', border: '1px solid #1E2D45', borderRadius: 10, color: '#F1F5F9', padding: '10px 12px' }}
                />
              </div>

              <div>
                <label style={{ display: 'block', marginBottom: 8, color: '#CBD5E1' }}>Role</label>
                <select
                  value={editForm.role}
                  onChange={(e) => setEditForm({ ...editForm, role: e.target.value })}
                  style={{ width: '100%', background: '#0B1220', border: '1px solid #1E2D45', borderRadius: 10, color: '#F1F5F9', padding: '10px 12px' }}
                >
                  {visibleRoles.map((role) => (
                    <option key={role} value={role}>{getRoleLabel(role as any)}</option>
                  ))}
                </select>
              </div>

              <div>
                <label style={{ display: 'block', marginBottom: 8, color: '#CBD5E1' }}>New Password</label>
                <input
                  type="password"
                  value={editForm.password}
                  onChange={(e) => setEditForm({ ...editForm, password: e.target.value })}
                  style={{ width: '100%', background: '#0B1220', border: '1px solid #1E2D45', borderRadius: 10, color: '#F1F5F9', padding: '10px 12px' }}
                />
                <small style={{ color: '#64748B', display: 'block', marginTop: 6 }}>Leave blank to keep the current password.</small>
              </div>

              <div>
                <label style={{ display: 'block', marginBottom: 8, color: '#CBD5E1' }}>Status</label>
                <select
                  value={editForm.is_active ? 'active' : 'inactive'}
                  onChange={(e) => setEditForm({ ...editForm, is_active: e.target.value === 'active' })}
                  style={{ width: '100%', background: '#0B1220', border: '1px solid #1E2D45', borderRadius: 10, color: '#F1F5F9', padding: '10px 12px' }}
                >
                  <option value="active">Active</option>
                  <option value="inactive">Inactive</option>
                </select>
              </div>

              <div style={{ display: 'flex', gap: 12, justifyContent: 'flex-end' }}>
                <button type="button" onClick={() => setShowEditModal(false)} style={{ background: 'transparent', border: '1px solid #1E2D45', color: '#E2E8F0', borderRadius: 10, padding: '10px 14px', cursor: 'pointer' }}>Cancel</button>
                <button type="submit" disabled={savingEdit} style={{ background: 'linear-gradient(135deg, #3B8EE8 0%, #2563EB 100%)', border: 'none', color: 'white', borderRadius: 10, padding: '10px 16px', cursor: 'pointer', fontWeight: 700, opacity: savingEdit ? 0.7 : 1 }}>
                  {savingEdit ? 'Saving…' : 'Save Changes'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {showModal && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(2,6,23,0.7)', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 20 }}>
          <div style={{ width: '100%', maxWidth: 520, background: '#111827', border: '1px solid #1E2D45', borderRadius: 18, padding: 24 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18 }}>
              <h2 style={{ margin: 0, fontSize: 24, color: '#F1F5F9' }}>Add User</h2>
              <button type="button" onClick={() => setShowModal(false)} style={{ background: 'transparent', color: '#94A3B8', border: 'none', fontSize: 24, cursor: 'pointer' }}>×</button>
            </div>

            <form onSubmit={handleCreateUser} style={{ display: 'grid', gap: 16 }}>
              <div>
                <label style={{ display: 'block', marginBottom: 8, color: '#CBD5E1' }}>Full Name</label>
                <input
                  required
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                  style={{ width: '100%', background: '#0B1220', border: '1px solid #1E2D45', borderRadius: 10, color: '#F1F5F9', padding: '10px 12px' }}
                />
              </div>

              <div>
                <label style={{ display: 'block', marginBottom: 8, color: '#CBD5E1' }}>Email</label>
                <input
                  required
                  type="email"
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                  style={{ width: '100%', background: '#0B1220', border: '1px solid #1E2D45', borderRadius: 10, color: '#F1F5F9', padding: '10px 12px' }}
                />
              </div>

              <div>
                <label style={{ display: 'block', marginBottom: 8, color: '#CBD5E1' }}>Password</label>
                <input
                  required
                  type="password"
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                  style={{ width: '100%', background: '#0B1220', border: '1px solid #1E2D45', borderRadius: 10, color: '#F1F5F9', padding: '10px 12px' }}
                />
                <small style={{ color: '#64748B', display: 'block', marginTop: 6 }}>Use at least 8 chars with uppercase + digit.</small>
              </div>

              <div>
                <label style={{ display: 'block', marginBottom: 8, color: '#CBD5E1' }}>Role</label>
                <select
                  value={form.role}
                  onChange={(e) => setForm({ ...form, role: e.target.value })}
                  style={{ width: '100%', background: '#0B1220', border: '1px solid #1E2D45', borderRadius: 10, color: '#F1F5F9', padding: '10px 12px' }}
                >
                  {visibleRoles.map((role) => (
                    <option key={role} value={role}>{getRoleLabel(role as any)}</option>
                  ))}
                </select>
              </div>

              <label style={{ display: 'flex', alignItems: 'center', gap: 10, color: '#CBD5E1' }}>
                <input
                  type="checkbox"
                  checked={form.is_active}
                  onChange={(e) => setForm({ ...form, is_active: e.target.checked })}
                />
                Active user
              </label>

              <div style={{ display: 'flex', gap: 12, justifyContent: 'flex-end' }}>
                <button type="button" onClick={() => setShowModal(false)} style={{ background: 'transparent', border: '1px solid #1E2D45', color: '#E2E8F0', borderRadius: 10, padding: '10px 14px', cursor: 'pointer' }}>Cancel</button>
                <button type="submit" disabled={submitting} style={{ background: 'linear-gradient(135deg, #3B8EE8 0%, #2563EB 100%)', border: 'none', color: 'white', borderRadius: 10, padding: '10px 16px', cursor: 'pointer', fontWeight: 700, opacity: submitting ? 0.7 : 1 }}>
                  {submitting ? 'Creating…' : 'Create User'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
