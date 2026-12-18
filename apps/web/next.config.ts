import createNextIntlPlugin from "next-intl/plugin";

export default createNextIntlPlugin()({
  output: process.env.PULSE_WEB_STANDALONE === "1" ? "standalone" : undefined,
});
