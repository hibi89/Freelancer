"""Fixed, privacy-preserving categories for Lighthouse audit errors."""

NODE_AUDIT_DIAGNOSTICS = r"""
function auditFailureKind(message) {
  if (typeof message !== 'string' || !message) return null;
  const text = message.slice(0, 4096);
  const kinds = [];
  if (/\b(?:NO_TRACE|NO_TRACING_STARTED|NO_NAVSTART|TRACE|TRACING)\b/i.test(text)) kinds.push('TRACE');
  if (/\b(?:NO_FCP|NO_LCP|FIRST CONTENTFUL PAINT|LARGEST CONTENTFUL PAINT)\b/i.test(text)) kinds.push('PAINT');
  if (/\b(?:NO_SCREENSHOTS|NO_SPEEDLINE_FRAMES|SCREENSHOTS?|SPEEDLINE)\b/i.test(text)) kinds.push('SCREENSHOT');
  if (/\b(?:TIMEOUT|TIMED OUT|DEADLINE_EXCEEDED)\b/i.test(text)) kinds.push('TIMEOUT');
  return kinds.length === 1 ? kinds[0] : 'UNKNOWN';
}
"""

AUDIT_KINDS = frozenset(('TRACE', 'PAINT', 'SCREENSHOT', 'TIMEOUT'))


def audit_failure_suffix(audits):
    """Only unanimous known categories refine the generic error reason."""
    kinds = [audit.get('auditFailureKind') for audit in audits]
    if kinds and all(isinstance(kind, str) and kind in AUDIT_KINDS for kind in kinds) and len(set(kinds)) == 1:
        return 'AUDIT_' + kinds[0]
    return 'AUDIT_ERROR'
