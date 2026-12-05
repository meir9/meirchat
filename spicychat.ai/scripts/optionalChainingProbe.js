// Optional chaining support probe. Must load before unsupportedBrowserFallback.js.
//
// The syntax is used directly, so engines without it (Chrome <=79, Opera <=66)
// fail to parse this file and never set the flag, while the fallback script —
// which stays parseable everywhere — reads it and renders the unsupported
// browser banner. It lives in its own file for exactly that reason: putting the
// syntax in the fallback script would make that script unparseable on the very
// browsers whose banner it exists to show.
//
// Do not replace this with `Function("return null?.x")()`. That form throws
// EvalError under the Content-Security-Policy served from `_headers`, which has
// no 'unsafe-eval', so every visitor on a supported browser would be told their
// browser is unsupported.
window.__SUPPORTS_OPTIONAL_CHAINING__ = null?.x === undefined;
