"""Read computed presentation, without changing production CSS."""
def inspect(page):
    return page.evaluate("""() => {
      const main=document.querySelector('[data-testid="stMain"]');
      const app=document.querySelector('[data-testid="stAppViewContainer"]');
      const styles = el => {
        const s=getComputedStyle(el), r=el.getBoundingClientRect();
        return {background:s.backgroundColor, color:s.color, border:s.borderTopColor,
          font:s.fontFamily, size:s.fontSize, width:Math.round(r.width), height:Math.round(r.height)};
      };
      const surfaces={};
      for(const [name,selector] of Object.entries({
        root:'[data-testid="stAppViewContainer"]',app:'[data-testid="stApp"]',
        main:'[data-testid="stMain"]',sidebar:'[data-testid="stSidebar"]',
        header:'[data-testid="stHeader"]', content:'[data-testid="stMainBlockContainer"]'
      })){
        const el=document.querySelector(selector);
        if(el)surfaces[name]=styles(el);
      }
      const palette={};
      for(const [role,selector] of Object.entries({
        headings:'h1,h2,h3,h4', captions:'[data-testid="stCaptionContainer"] p',
        panels:'article,[data-testid="stExpander"],.page-panel,.ux136e-panel,.ux136d-city',
        inputs:'input,textarea,[data-baseweb="select"]',buttons:'button',
        selected:'[aria-pressed="true"],[aria-selected="true"]'
      })){
        const entries=new Map();
        for(const el of main.querySelectorAll(selector)){
          if(!el.getClientRects().length)continue;
          const s=styles(el), key=JSON.stringify([s.background,s.color,s.border,s.font,s.size]);
          if(!entries.has(key))entries.set(key,{background:s.background,color:s.color,border:s.border,font:s.font,size:s.size,count:0});
          entries.get(key).count++;
        }
        palette[role]=Array.from(entries.values());
      }
      const tokens={};
      const s=getComputedStyle(document.documentElement);
      for(const name of ['--ui-page-bg','--ui-bg','--ui-heading','--ui-border','--ui-link','--petrol','--sand','--muted'])tokens[name]=s.getPropertyValue(name).trim();
      return {surfaces,palette,tokens,geometry:{width:main.clientWidth,scrollWidth:main.scrollWidth,
        height:main.clientHeight,scrollHeight:main.scrollHeight},fonts:Array.from(document.fonts).filter(f=>f.status==='loaded').map(f=>f.family+':'+f.weight).sort()};
    }""")
