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
      // Metrics are descriptive: a high count is not automatically a UX defect.
      const visible = el => el.getClientRects().length && getComputedStyle(el).visibility!=='hidden' && !el.closest('[aria-hidden="true"]');
      const elements = selector => [...main.querySelectorAll(selector)].filter(visible);
      const count = selector => elements(selector).length;
      const first=elements('h1,h2,h3,.page-title,.section-title')[0];
      const nav=main.querySelector('.st-key-ux64_public_task');
      const box=main.querySelector('[data-testid="stMainBlockContainer"]');
      const mainTop=main.getBoundingClientRect().top;
      const texts=elements('p,h1,h2,h3,h4').map(el=>el.innerText.trim()).filter(t=>t.length>=25);
      const repeats=new Map();
      for(const t of texts) repeats.set(t,(repeats.get(t)||0)+1);
      const primary=elements('button[kind="primary"],button[data-testid="stBaseButton-primary"]');
      const ux={heading_count:count('h1,h2,h3,h4'),buttons:count('button'),tabs:count('[role="tab"]'),
        inputs:count('input,textarea,[role="combobox"]'),expanders:count('[data-testid="stExpander"]'),
        dataframes:count('[data-testid="stDataFrame"]'),metrics:count('[data-testid="stMetric"]'),
        charts:count('[data-testid="stVegaLiteChart"],[data-testid="stPlotlyChart"],[data-testid="stDeckGlJsonChart"]'),
        text_blocks:texts.length,text_characters:texts.reduce((n,t)=>n+t.length,0),
        repeated_text:[...repeats].filter(([,n])=>n>1).map(([text,count])=>({text:text.slice(0,180),count})).slice(0,30),
        first_heading_y:first?Math.round(first.getBoundingClientRect().top-mainTop):null,
        public_nav_height:nav?Math.round(nav.getBoundingClientRect().height):null,
        content_width:box?Math.round(box.getBoundingClientRect().width):null,
        primary_actions:primary.map(el=>({label:el.innerText.trim(),y:Math.round(el.getBoundingClientRect().top-mainTop),above_fold:el.getBoundingClientRect().bottom<=main.getBoundingClientRect().bottom,disabled:el.disabled}))};
      return {surfaces,palette,tokens,ux,geometry:{width:main.clientWidth,scrollWidth:main.scrollWidth,
        height:main.clientHeight,scrollHeight:main.scrollHeight},fonts:Array.from(document.fonts).filter(f=>f.status==='loaded').map(f=>f.family+':'+f.weight).sort()};
    }""")
