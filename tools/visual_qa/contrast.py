"""Measure text/background contrast of real comparison content.

A scoped DOM audit for solid backgrounds, not a full WCAG certification.
Gradients, images, filters and pseudo-elements are outside its coverage.
"""
import math

def composite(fg, bg):
    a = fg[3]
    return [fg[i] * a + bg[i] * (1-a) for i in range(3)]

def luminance(rgb):
    channels = [c/255 for c in rgb]
    return sum(w * (c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4)
               for c,w in zip(channels, (.2126,.7152,.0722)))

def contrast_ratio(foreground, background):
    a,b = sorted((luminance(foreground), luminance(background)))
    return (b+.05)/(a+.05)

def evaluate_contrast(page, *, global_scope=False, root_selector=None):
    """Audit existing surfaces or a specific visible component selector."""
    samples = page.evaluate("""({globalScope, rootSelector}) => {
        const main=document.querySelector('[data-testid="stMain"]');
        const roots=[...main.querySelectorAll('.ux136d-summary,.ux136d-tradeoffs,.ux136d-pending')];
        const heads=[...main.querySelectorAll('h4')].filter(e =>
            ['O que pesa na decisão','O que diferencia as cidades?','O que ainda pode mudar a decisão','Continuar planejamento'].includes(e.textContent.trim()));
        const extras=[...main.querySelectorAll('.st-key-ux114_preferred_base,.st-key-ux114_open_review,.st-key-rec03a_handoff_planning')];
        const rootSet=rootSelector?[...document.querySelectorAll(rootSelector)]:globalScope?[main,...document.querySelectorAll('[data-testid="stSidebar"]')]:[...roots,...heads,...extras];
        const seen=new Set(), samples=[];
        // Normalize any computed CSS color through an actual canvas pixel.
        const ctx=document.createElement('canvas').getContext('2d',{willReadFrequently:true});
        function rgba(color) {
            ctx.canvas.width=1;ctx.canvas.height=1;
            ctx.clearRect(0,0,1,1);ctx.fillStyle=color;ctx.fillRect(0,0,1,1);
            const [r,g,b,a]=ctx.getImageData(0,0,1,1).data;
            return [r,g,b,a/255];
        }
        for (const root of rootSet) {
            const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
            while(walker.nextNode()){
                const node=walker.currentNode, text=node.textContent.trim(), el=node.parentElement;
                if(!text || seen.has(node) || el.closest('script,style,svg,[aria-hidden="true"]')) continue;
                // Chromium can expose stale Range geometry inside closed
                // nested details while layout is settling. Only the direct
                // summary is rendered in a closed native disclosure.
                let concealed=false;
                for(let disclosure=el.closest('details');disclosure;disclosure=disclosure.parentElement?.closest('details')){
                    if(disclosure.open) continue;
                    const summary=[...disclosure.children].find(child=>child.tagName==='SUMMARY');
                    if(!summary || !summary.contains(el)){concealed=true;break;}
                }
                if(concealed) continue;
                const range=document.createRange();range.selectNodeContents(node);
                if(!range.getClientRects().length) continue;
                seen.add(node);
                let p=el, layers=[], opacity=1, unsupported=false, hidden=false;
                while(p){
                    const st=getComputedStyle(p);
                    if(st.visibility==='hidden'||st.display==='none'||+st.opacity===0){hidden=true;break;}
                    opacity*=Number(st.opacity);
                    if(st.backgroundImage!=='none'||st.filter!=='none'){unsupported=true;}
                    const bg=rgba(st.backgroundColor);
                    layers.push(bg);
                    if(bg[3]>=1) break;
                    p=p.parentElement;
                }
                if(hidden) continue;
                const style=getComputedStyle(el);
                samples.push({text:text.slice(0,180),scope:globalScope?(main.contains(el)?'main':'sidebar'):roots.some(r=>r.contains(el))?'summary':heads.includes(el)||heads.some(r=>r.contains(el))?'heading':'control',
                    foreground:rgba(style.color),layers,opacity,unsupported,
                    fontSize:parseFloat(style.fontSize),fontWeight:parseInt(style.fontWeight)||400});
            }
        }
        return samples;
    }""",{"globalScope":global_scope,"rootSelector":root_selector})
    issues=[]; measured=0; unsupported=0; minimum=None
    for sample in samples:
        if sample["unsupported"]:
            unsupported+=1
            continue
        bg=[255,255,255]
        for layer in reversed(sample["layers"]):
            bg=composite(layer,bg)
        fg=sample["foreground"].copy()
        fg[3]*=sample["opacity"]
        ratio=contrast_ratio(composite(fg,bg),bg)
        threshold=3 if sample["fontSize"]>=24 or (sample["fontSize"]>=18.66 and sample["fontWeight"]>=700) else 4.5
        measured+=1
        minimum=ratio if minimum is None else min(minimum,ratio)
        if ratio+1e-6<threshold:
            issues.append({"scope":sample["scope"],"text":sample["text"],"ratio":round(ratio,2),"required":threshold})
    return {"measured":measured,"unsupported":unsupported,"minimum":round(minimum,2) if minimum is not None else None,"issues":issues}
