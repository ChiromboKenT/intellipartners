import type { AuditSubmissionPayload, AuditSubmissionResponse } from '../types/audit';

export async function submitAuditRequest(
  payload: AuditSubmissionPayload
): Promise<AuditSubmissionResponse> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 12000);

  try {
    const response = await fetch('/api/contact', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });

    const data = (await response.json()) as AuditSubmissionResponse;
    if (!response.ok || !data.ok) {
      return { ok: false, error: data.error || 'Submission failed. Please try again.' };
    }
    return data;
  } catch (error) {
    if ((error as Error).name === 'AbortError') {
      return { ok: false, error: 'Request timed out. Please use the direct email fallback.' };
    }
    return { ok: false, error: 'Unable to reach the server. Check your connection.' };
  } finally {
    clearTimeout(timeoutId);
  }
}
