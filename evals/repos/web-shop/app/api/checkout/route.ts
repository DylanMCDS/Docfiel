import { createSession } from "../../../lib/payments";

export async function POST(request: Request) {
  return Response.json(await createSession(await request.json()));
}
