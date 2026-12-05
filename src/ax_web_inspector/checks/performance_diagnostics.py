"""Fixed, privacy-preserving categories for Lighthouse audit errors."""

NODE_AUDIT_DIAGNOSTICS = r"""
function auditFailureKind(message) {
  if (typeof message !== 'string' || !message) return null;
  const text = message.slice(0, 4096);
  const traceCodes = new Set((text.match(/\b(?:NO_TRACE|NO_TRACING_STARTED|NO_NAVSTART|NO_RESOURCE_REQUEST|NO_DCL)\b/gi) ?? [])
    .map(code => code.toUpperCase()));
  const kinds = [];
  if (traceCodes.size || /\b(?:TRACE|TRACING)\b/i.test(text)) kinds.push('TRACE');
  if (/\b(?:NO_FCP|NO_LCP|FIRST CONTENTFUL PAINT|LARGEST CONTENTFUL PAINT)\b/i.test(text)) kinds.push('PAINT');
  if (/\b(?:NO_SCREENSHOTS|NO_SPEEDLINE_FRAMES|SCREENSHOTS?|SPEEDLINE)\b/i.test(text)) kinds.push('SCREENSHOT');
  if (/\b(?:TIMEOUT|TIMED OUT|DEADLINE_EXCEEDED)\b/i.test(text)) kinds.push('TIMEOUT');
  if (kinds.length !== 1) return 'UNKNOWN';
  if (kinds[0] === 'TRACE' && traceCodes.size === 1) return 'TRACE_' + [...traceCodes][0];
  return kinds[0];
}
"""

TRACE_KINDS = frozenset(('TRACE', 'TRACE_NO_TRACE', 'TRACE_NO_TRACING_STARTED',
                         'TRACE_NO_NAVSTART', 'TRACE_NO_RESOURCE_REQUEST', 'TRACE_NO_DCL'))
AUDIT_KINDS = TRACE_KINDS | {'PAINT', 'SCREENSHOT', 'TIMEOUT'}


def audit_failure_suffix(audits):
    """Only unanimous known categories refine the generic error reason."""
    kinds = [audit.get('auditFailureKind') for audit in audits]
    if kinds and all(isinstance(kind, str) and kind in AUDIT_KINDS for kind in kinds):
        observed = set(kinds)
        if len(observed) == 1:
            return 'AUDIT_' + kinds[0]
        if observed <= TRACE_KINDS:
            return 'AUDIT_TRACE'
    return 'AUDIT_ERROR'
