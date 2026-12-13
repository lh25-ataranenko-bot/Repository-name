import { headers } from "next/headers";
import { setVisitorAddress } from "./api";

/** Passes the visitor's address (set by Caddy) on to the API during server rendering, so that the API's rate limit
 * counts each visitor separately instead of all of them as the web server. Imported by the root layout and the
 * sitemap; outside a request (build time) headers() throws and nothing is forwarded. */
setVisitorAddress(async () => {
  const h = await headers();
  return h.get("x-forwarded-for")?.split(",")[0].trim() || h.get("x-real-ip");
});
