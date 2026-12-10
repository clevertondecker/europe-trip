"""QA-B1: narrow, descriptive probes for visible critical text and layout."""
READABILITY = r"""() => {
  const main = document.querySelector('[data-testid="stMain"]');
  if (!main) throw Error('Missing main');
  const tolerance = 2, issues = [];
  const visible = el => el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden' && !el.closest('[aria-hidden="true"]');
  const rect = r => ({left: Math.round(r.left), top: Math.round(r.top), width: Math.round(r.width), height: Math.round(r.height)});
  const record = (kind, el, text, observed) => issues.push({kind, text: text.slice(0,180),
    component: el.closest('[class*="st-key-"]')?.className || el.className || el.tagName,
    box: rect(el.getBoundingClientRect()), observed});
  if (main.scrollWidth > main.clientWidth + tolerance) record('main-overflow', main, '', {width:main.clientWidth,scrollWidth:main.scrollWidth});
  const targets = new Set(main.querySelectorAll('button, .journey-stat__value, .ux137f-money, [data-testid="stMetricValue"], [class*="st-key-ux53_row_destinations_"] strong, [class*="st-key-ux53_row_destinations_"] summary'));
  let measured = 0;
  for (const el of targets) {
    if (!visible(el) || !el.innerText.trim()) continue;
    measured++;
    const money = el.matches('.journey-stat__value,.ux137f-money,[data-testid="stMetricValue"]');
    const button = el.matches('button');
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      if (!visible(node.parentElement) || !node.textContent.trim()) continue;
      const range = document.createRange();
      range.selectNodeContents(node);
      const whole = [...range.getClientRects()].filter(r => r.width > .1 && r.height > .1);
      for (let ancestor = node.parentElement; ancestor && ancestor !== main; ancestor = ancestor.parentElement) {
        const style = getComputedStyle(ancestor), box = ancestor.getBoundingClientRect();
        const clipX = ['hidden','clip'].includes(style.overflowX) || (button && ancestor === el);
        const clipY = ['hidden','clip'].includes(style.overflowY);
        if (whole.some(r => (clipX && (r.left < box.left-tolerance || r.right > box.right+tolerance)) || (clipY && (r.top < box.top-tolerance || r.bottom > box.bottom+tolerance)))) {
          record('clipped-text',el,node.textContent,{ancestor:ancestor.tagName,rect:rect(box)}); break;
        }
      }
      // Normal wrapping between words is legal. Flag only a number or a
      // meaningful word broken into multiple rendered lines in critical UI.
      const pattern = money ? /\d[\d.,]*\d|\d/g : /[\p{L}\p{N}]{4,}/gu;
      for (const match of node.textContent.matchAll(pattern)) {
        range.setStart(node,match.index); range.setEnd(node,match.index+match[0].length);
        const parts=[...range.getClientRects()].filter(r=>r.width>.1&&r.height>.1);
        if (parts.length>1 && Math.max(...parts.map(r=>r.top))-Math.min(...parts.map(r=>r.top))>tolerance) {
          record(money?'split-number':'split-word',el,match[0],{lines:parts.map(rect)});
        }
      }
    }
  }
  return {measured, issues};
}"""

def inspect_readability(page):
    return page.evaluate(READABILITY)


def self_test(browser):
    """Exercise real layout, not fabricated measurement dictionaries."""
    page=browser.new_page(viewport={"width":390,"height":844})
    try:
        page.set_content('''<style>body{margin:0;font:16px monospace}main{width:390px;height:700px;overflow:auto}button{font:inherit}</style>
        <main data-testid="stMain"><div class="journey-stat__value" style="width:35px;overflow-wrap:anywhere">R$ 61.437,52</div>
        <button style="width:40px;white-space:nowrap;overflow:hidden">Confirmar troca</button>
        <div class="st-key-ux53_row_destinations_0" style="width:25px;overflow-wrap:anywhere"><strong>Freiburg</strong></div>
        <div style="width:500px">Excesso</div></main>''')
        negative=inspect_readability(page)
        expected={'split-number','clipped-text','split-word','main-overflow'}
        if not expected <= {x['kind'] for x in negative['issues']}:
            raise AssertionError(f'QA-B1 negative controls missing: {negative}')
        page.set_content('''<style>body{margin:0;font:16px monospace}main{width:390px;height:700px;overflow:auto}button{font:inherit}</style>
        <main data-testid="stMain"><div class="journey-stat__value">R$ 61.437,52</div>
        <button style="width:125px;white-space:normal">Confirmar troca</button>
        <div class="st-key-ux53_row_destinations_0" style="width:150px"><strong>Freiburg Breisgau</strong></div>
        <div style="width:200px;overflow-x:auto"><table style="width:500px"><tr><td>Local scroll</td></tr></table></div></main>''')
        positive=inspect_readability(page)
        if positive['measured']!=3 or positive['issues']:
            raise AssertionError(f'QA-B1 positive controls failed: {positive}')
        return {'negative':negative,'positive':positive}
    finally:
        page.close()
