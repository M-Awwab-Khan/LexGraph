export type Collection = "fresh" | "historical";
export type Source = {
  url?: string;
  snapshot_sha256?: string;
  locator?: string;
};
export type Evidence = {
  id: string;
  node_id?: string;
  state: string;
  text: string;
  verified: boolean;
  covered_from: string;
  covered_until: string;
  sources: Source[];
  supporting_version_ids?: string[];
};
export type Claim = {
  text: string;
  citations: string[];
  flags?: { kind: string }[];
};
export type Answer = {
  status: string;
  as_of: string;
  assumed_date: boolean;
  answer: string;
  claims: Claim[];
  rejected_claims: Claim[];
  evidence: Evidence[];
  verification_status: string;
  abstained: boolean;
  coverage_gaps: unknown[];
  truncated: boolean;
  date_warnings: string[];
  scope_note?: string;
  message?: string;
};
export type Catalog = {
  items: {
    id: string;
    label: string;
    coverage: { from: string; until: string; state: string }[];
  }[];
};
export type Version = Evidence & { node_id: string; review_id?: string };
export type History = {
  status: string;
  as_of: string;
  items: {
    version: Version;
    event: { kind: string; instrument?: string };
    instrument?: {
      title?: string;
      assent_on?: string;
      effective_on?: string;
    } | null;
    relative_to_as_of: string;
  }[];
};
export type Article = {
  status: string;
  as_of: string;
  version: Version | null;
  reason?: string;
};
export function safeUrl(value?: string): string | undefined {
  try {
    const u = new URL(value || "");
    return ["http:", "https:"].includes(u.protocol) ? u.href : undefined;
  } catch {
    return undefined;
  }
}
export function provision(id: string) {
  return id
    .split("/version/")[0]
    .replaceAll("/", " › ")
    .replace(/^article /, "Article ");
}
export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api/lexgraph/${path}`, {
    ...init,
    cache: "no-store",
  });
  const body = await response.json();
  if (!response.ok)
    throw new Error(
      body.message || "The local research service is unavailable.",
    );
  return body as T;
}
