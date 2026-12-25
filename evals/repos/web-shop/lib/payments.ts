export async function createSession(cart: unknown) {
  const key = process.env.STRIPE_SECRET_KEY;
  return { cart, ready: Boolean(key), site: process.env.NEXT_PUBLIC_SITE_URL };
}
