import { Container, getContainer } from "@cloudflare/containers";

interface Env {
  BACKEND: DurableObjectNamespace<KanbanBackend>;
  MONGO_URI: string;
  DATABASE_NAME: string;
  SUPABASE_URL: string;
  SUPABASE_ANON_KEY: string;
  SUPABASE_JWT_SECRET: string;
  VERIFY_JWT_SIGNATURE: string;
  DEBUG: string;
}

export class KanbanBackend extends Container<Env> {
  defaultPort = 8080;
  sleepAfter = "15m";
  envVars = {
    MONGO_URI: this.env.MONGO_URI,
    DATABASE_NAME: this.env.DATABASE_NAME,
    SUPABASE_URL: this.env.SUPABASE_URL,
    SUPABASE_ANON_KEY: this.env.SUPABASE_ANON_KEY,
    SUPABASE_JWT_SECRET: this.env.SUPABASE_JWT_SECRET,
    VERIFY_JWT_SIGNATURE: this.env.VERIFY_JWT_SIGNATURE,
    DEBUG: this.env.DEBUG,
  };
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    return getContainer(env.BACKEND, "primary").fetch(request);
  },
} satisfies ExportedHandler<Env>;
