// process.env.COMMENTED_OUT is not read
export const baseUrl = process.env.NEXT_PUBLIC_BASE_URL ?? "http://localhost:3000";
export const token = process.env["API_TOKEN"];
const { DATABASE_URL, REDIS_URL: redis = "" } = process.env;
export const again = process.env.API_TOKEN;
export const help = "set process.env.ONLY_IN_A_STRING";
export const db = [DATABASE_URL, redis];
