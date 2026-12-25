// Zugangsprüfung. Cloudflare Access steht vor dem Worker und meldet die
// Person an; der Worker prüft zusätzlich selbst das Access-Token. So bleibt
// das Dashboard auch dann zu, wenn Access falsch eingerichtet ist oder der
// Worker über eine Adresse ohne Access erreichbar wäre.
// Es gelten zwei getrennte Allowlists: ALLOWED_EMAILS für Personen und
// STATUS_CLIENT_ID für genau das eine Service-Token der Status-Adresse (#794).
//
// Vorgehen nach der Cloudflare-Doku "Validate JWTs":
// https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/

import { createRemoteJWKSet, jwtVerify } from 'jose';

type KeyResolver = Parameters<typeof jwtVerify>[1];

export interface AccessEnv {
  TEAM_DOMAIN?: string;
  POLICY_AUD?: string;
  ALLOWED_EMAILS?: string;
  /** Client-ID des einen Service-Tokens für den Live-Status (#794); fehlt sie, gilt kein Service-Token. */
  STATUS_CLIENT_ID?: string;
  DEV_NO_AUTH?: string;
}

export type AuthResult =
  | { ok: true; email: string; service?: boolean }
  | { ok: false; status: 403 | 503; reason: string };

export interface AuthenticateOptions {
  /** Nur die Status-Adresse (#794) nimmt ein Cloudflare-Access-Service-Token ohne E-Mail an. */
  allowService?: boolean;
}

const TEAM_DOMAIN_PATTERN = /^https:\/\/[a-z0-9-]+\.cloudflareaccess\.com$/;
const LOCAL_HOSTS = new Set(['localhost', '127.0.0.1', '[::1]']);

/**
 * ALLOWED_EMAILS: kommagetrennte Adressen, je Adresse optional mit voreingestellter
 * Sprache ("a@example.com,b@example.com=bs"). Hier zählt nur die Adresse.
 */
export function allowedEmails(value: string | undefined): string[] {
  return (value ?? '').split(',').map((entry) => entry.split('=')[0].trim().toLowerCase()).filter(Boolean);
}

// #524 (G14): Der Schlüsselsatz von Cloudflare Access lebt auf Modulebene, je Team-Domain einer. jose hält darin
// die geladenen Zertifikate und lädt nur nach Ablauf oder bei unbekannter Schlüssel-ID neu. Vorher entstand er
// je Anfrage neu, und jede Anfrage holte die Zertifikate.
const remoteKeys = new Map<string, KeyResolver>();

/** Schlüsselsatz für diese Team-Domain; `create` ist nur für Tests austauschbar. */
export function accessKeys(teamDomain: string, create: (url: URL) => KeyResolver = (url) => createRemoteJWKSet(url)): KeyResolver {
  let keys = remoteKeys.get(teamDomain);
  if (!keys) {
    keys = create(new URL(`${teamDomain}/cdn-cgi/access/certs`));
    remoteKeys.set(teamDomain, keys);
  }
  return keys;
}

/** Nur für Tests: vergisst die gemerkten Schlüsselsätze. */
export function resetAccessKeysForTests(): void {
  remoteKeys.clear();
}

const deny = (reason: string): AuthResult => ({ ok: false, status: 403, reason });
const unconfigured = (reason: string): AuthResult => ({ ok: false, status: 503, reason });

export async function authenticate(
  request: Request,
  env: AccessEnv,
  keyResolver?: KeyResolver,
  options: AuthenticateOptions = {},
): Promise<AuthResult> {
  // Nur für die lokale Entwicklung: DEV_NO_AUTH steht in .dev.vars, die nie deployt wird,
  // und gilt zusätzlich nur für localhost.
  if (env.DEV_NO_AUTH === 'true' && LOCAL_HOSTS.has(new URL(request.url).hostname)) {
    return { ok: true, email: 'lokal (ohne Login)' };
  }

  const teamDomain = env.TEAM_DOMAIN ?? '';
  const audience = env.POLICY_AUD ?? '';
  const allowed = allowedEmails(env.ALLOWED_EMAILS);
  if (!TEAM_DOMAIN_PATTERN.test(teamDomain)) return unconfigured('team_domain_missing_or_invalid');
  if (!audience) return unconfigured('policy_aud_missing');
  if (allowed.length === 0) return unconfigured('allowed_emails_missing');

  // Die Doku empfiehlt den Header statt des Cookies CF_Authorization.
  const token = request.headers.get('cf-access-jwt-assertion');
  if (!token) return deny('token_missing');

  let payload: Record<string, unknown>;
  try {
    const keys = keyResolver ?? accessKeys(teamDomain);
    ({ payload } = await jwtVerify(token, keys, { issuer: teamDomain, audience, algorithms: ['RS256'] }));
  } catch (error) {
    // jose-Fehlercodes wie ERR_JWT_EXPIRED; der Token-Inhalt wird nie geloggt.
    const code = (error as { code?: unknown }).code;
    return deny(typeof code === 'string' ? code : 'token_invalid');
  }
  const email = typeof payload.email === 'string' ? payload.email.toLowerCase() : '';
  if (email) {
    // Personen-Token: Es gilt ausschließlich die Allowlist ALLOWED_EMAILS.
    if (!allowed.includes(email)) return deny('email_not_allowed');
    return { ok: true, email };
  }

  // Kein E-Mail-Anspruch: Cloudflare-Access-Service-Token (type app, leeres sub, common_name ist die Client-ID).
  // Auch dafür gilt eine Allowlist: nur die exakte Client-ID aus STATUS_CLIENT_ID, und nur auf der Status-Adresse
  // (allowService). Ohne STATUS_CLIENT_ID oder mit jeder anderen Client-ID bleibt es bei email_missing; so lässt
  // auch eine zu weite Access-Policy kein fremdes Service-Token herein.
  if (options.allowService) {
    const serviceAllowlist = (env.STATUS_CLIENT_ID ?? '').trim();
    const commonName = typeof payload.common_name === 'string' ? payload.common_name : '';
    const serviceClaims = payload.type === 'app' && payload.sub === '';
    if (serviceAllowlist !== '' && serviceClaims && commonName === serviceAllowlist) {
      return { ok: true, email: '', service: true };
    }
  }
  return deny('email_missing');
}
