import { Container, getContainer } from "@cloudflare/containers";

interface Env {
  BACKEND: DurableObjectNamespace<KanbanBackend>;
  MONGO_URI: string;
  DATABASE_NAME: string;
  CLERK_SECRET_KEY: string;
  CLERK_AUTHORIZED_PARTIES: string;
  DEBUG: string;
}

export class KanbanBackend extends Container<Env> {
  defaultPort = 8080;
  sleepAfter = "4h";
  envVars = {
    MONGO_URI: this.env.MONGO_URI,
    DATABASE_NAME: this.env.DATABASE_NAME,
    CLERK_SECRET_KEY: this.env.CLERK_SECRET_KEY,
    CLERK_AUTHORIZED_PARTIES: this.env.CLERK_AUTHORIZED_PARTIES,
    DEBUG: this.env.DEBUG,
  };
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    return getContainer(env.BACKEND, "primary").fetch(request);
  },
} satisfies ExportedHandler<Env>;
