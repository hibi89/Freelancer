"""Bounded layout and solid-background contrast candidates, not WCAG conformance."""
from .behavior import Finding

UI_EXTRA_SCRIPT = r"""() => {
  const LIMIT = 200;
  const visible = e => { const r=e.getBoundingClientRect(), s=getComputedStyle(e); return r.width>0 && r.height>0 && s.visibility==='visible' && s.display!=='none'; };
  const controls = document.querySelectorAll('button,a[href],input:not([type=hidden]),select,textarea');
  const indices = Array.from({length:Math.min(controls.length,LIMIT)},(_,i)=>i).filter(i=>visible(controls[i]));
  const sample = indices.map(i=>controls[i]);
  const rects = sample.map(e=>e.getBoundingClientRect());
  const overlaps = new Set();
  const clipped = [];
  for(let i=0;i<sample.length;i++) {
    const e=sample[i], r=rects[i], s=getComputedStyle(e);
    if ((['hidden','clip'].includes(s.overflowX) && e.scrollWidth>e.clientWidth+1) || (['hidden','clip'].includes(s.overflowY) && e.scrollHeight>e.clientHeight+1)) clipped.push({index:indices[i]});
    for(let j=i+1;j<sample.length;j++) {
      if(e.contains(sample[j]) || sample[j].contains(e)) continue;
      const t=rects[j], w=Math.min(r.right,t.right)-Math.max(r.left,t.left), h=Math.min(r.bottom,t.bottom)-Math.max(r.top,t.top);
      if(w>2 && h>2 && w*h>=.2*Math.min(r.width*r.height,t.width*t.height)) {overlaps.add(i); overlaps.add(j);}
    }
  }
  const parse = v => {const m=/^rgba?\(\s*(\d+(?:\.\d+)?),\s*(\d+(?:\.\d+)?),\s*(\d+(?:\.\d+)?)(?:,\s*(\d+(?:\.\d+)?))?\s*\)$/.exec(v); return m?[+m[1],+m[2],+m[3],m[4]===undefined?1:+m[4]]:null;};
  const lum = rgb => rgb.slice(0,3).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
  const text = document.querySelectorAll('p,span,a,button,label,h1,h2,h3,h4,h5,h6,li,td,th,div');
  let measured=0, low=0, unknown=0;
  const contrastDetails = [];
  for(let i=0;i<Math.min(text.length,LIMIT);i++) {
    const e=text[i];
    if(!visible(e) || !Array.from(e.childNodes).some(n=>n.nodeType===3 && n.textContent.trim())) continue;
    const s=getComputedStyle(e), fg=parse(s.color);
    let bg=null, complex=!fg || fg[3]!==1;
    for(let a=e;a;a=a.parentElement) {
      const x=getComputedStyle(a), c=parse(x.backgroundColor);
      if(x.opacity!=='1' || x.backgroundImage!=='none' || x.filter!=='none' || x.mixBlendMode!=='normal' || !c || (c[3]>0 && c[3]<1)) {complex=true; break;}
      if(bg===null && c[3]===1) bg=c;
    }
    if(complex || !bg) {unknown++;continue;}
    const f=lum(fg), b=lum(bg), ratio=(Math.max(f,b)+.05)/(Math.min(f,b)+.05);
    const size=parseFloat(s.fontSize), weight=parseFloat(s.fontWeight);
    const threshold=(size>=24 || (size>=18.6667 && weight>=700))?3:4.5;
    measured++; if(ratio<threshold) {low++; contrastDetails.push({index:i, ratio, threshold});}
  }
  return {control_sample:sample.length, control_omitted:Math.max(0,controls.length-LIMIT), overlapping_controls:overlaps.size, clipped_controls:clipped.length, contrast_measured:measured, low_contrast:low, contrast_unknown:unknown+Math.max(0,text.length-LIMIT), overlapping_indices:Array.from(overlaps,i=>({index:indices[i]})), clipped_indices:clipped, contrast_details:contrastDetails};
}"""


def extra_ui_findings(observation):
    p = observation.page_index
    vp = 'x'.join(map(str, observation.viewport))
    data = observation.dom.get('ui_extra') if observation.outcome in ('OBSERVED_FIXTURE', 'OBSERVED_SCOPED') else None
    keys = ('control_sample', 'control_omitted', 'overlapping_controls', 'clipped_controls', 'contrast_measured', 'low_contrast', 'contrast_unknown')
    if (not isinstance(data, dict) or any(type(data.get(k)) is not int or not 0 <= data[k] <= 10_000_000 for k in keys)
            or data['control_sample'] > 200 or data['contrast_measured'] > 200
            or max(data['overlapping_controls'], data['clipped_controls']) > data['control_sample']
            or data['low_contrast'] > data['contrast_measured']):
        return [Finding(req, rule, p, 'NOT_RUN', 'INFO', viewport=vp) for req, rule in [('R07', 'layout_sample_unavailable'), ('R08', 'contrast_sample_unavailable')]]
    rows = []
    for rule, count in [('overlapping_control_candidates', data['overlapping_controls']), ('clipped_control_candidates', data['clipped_controls'])]:
        outcome = 'WARN' if count else 'PASS' if data['control_sample'] and not data['control_omitted'] else 'NOT_RUN'
        rows.append(Finding('R07', rule, p, outcome, 'MEDIUM' if count else 'INFO', count, vp))
    if data['control_omitted']:
        rows.append(Finding('R07', 'layout_sample_limit', p, 'NOT_RUN', 'INFO', data['control_omitted'], vp))
    count = data['low_contrast']
    outcome = 'WARN' if count else 'PASS' if data['contrast_measured'] and not data['contrast_unknown'] else 'NOT_RUN'
    rows.append(Finding('R08', 'solid_background_contrast_candidates', p, outcome, 'MEDIUM' if count else 'INFO', count, vp))
    rows.append(Finding('R08', 'contrast_sample_coverage', p, 'NOT_RUN' if data['contrast_unknown'] or not data['contrast_measured'] else 'PASS', 'INFO', data['contrast_unknown'], vp))
    return rows
