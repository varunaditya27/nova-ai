import path from "node:path";
import type { NextConfig } from "next";

// Pin the project root to *this* directory. A stray package-lock.json in $HOME otherwise makes
// Next detect the workspace root as $HOME, so it resolves frontend's node_modules and relative CSS
// imports from the wrong base (MODULE_NOT_FOUND). __dirname is this file's dir under Next's loader.
const PROJECT_ROOT = path.resolve(__dirname);

const nextConfig: NextConfig = {
  output: "standalone", // the Docker image runs the traced server (docker/frontend.Dockerfile)
  devIndicators: false,
  turbopack: { root: PROJECT_ROOT },
  outputFileTracingRoot: PROJECT_ROOT,
};

export default nextConfig;
