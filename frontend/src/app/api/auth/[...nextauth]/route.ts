import NextAuth from 'next-auth'

const handler = NextAuth({
  providers: [],
  pages: {
    signIn: '/login',
  },
  session: {
    strategy: 'jwt',
  },
  secret: process.env.NEXTAUTH_SECRET || 'secret_for_development_only',
})

export { handler as GET, handler as POST }
