// Runs the built app the way the Docker image does. `next start` does not serve a standalone build,
// and the standalone server expects its static files beside it.
import { cpSync, existsSync } from "node:fs";

const built = ".next/standalone";
if (!existsSync(`${built}/server.js`)) {
  console.error("Nothing built yet. Run: npm run build");
  process.exit(1);
}
cpSync(".next/static", `${built}/.next/static`, { recursive: true });
cpSync("public", `${built}/public`, { recursive: true });
await import(`../${built}/server.js`);
