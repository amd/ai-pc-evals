// The website's Worker: every other address redirects to ai-pc-evals.com; the rest is the static files.
const MAIN = "ai-pc-evals.com";
const ALIASES = new Set(["www.ai-pc-evals.com", "ai-pc-evals.dev", "www.ai-pc-evals.dev"]);

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (ALIASES.has(url.hostname)) {
      url.hostname = MAIN;
      url.protocol = "https:";
      return Response.redirect(url.toString(), 301);
    }
    return env.ASSETS.fetch(request);
  },
};
