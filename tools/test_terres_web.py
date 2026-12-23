from playwright.sync_api import sync_playwright
from pathlib import Path
from PIL import Image
import os,sys
out=Path(os.environ['TMPDIR']);url=sys.argv[1]
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=str(out/'chromium'));p=b.new_page(viewport={'width':1440,'height':930});err=[];p.on('pageerror',lambda e:err.append(str(e)));p.on('response',lambda r:err.append(r.url) if r.status>=400 else None);p.set_default_timeout(5000);p.goto(url);p.wait_for_selector('#layer');p.wait_for_function('window.ready===true');p.evaluate('document.fonts.ready');p.screenshot(path=out/'run.png');Image.open(out/'run.png').resize((1008,651)).save(out/'run-sm.png');p.select_option('#layer','sol');p.click('#prev');p.click('#play');p.wait_for_timeout(700);p.click('#play');p.click('#west');p.click('#scar');p.click('#method');p.keyboard.press('Escape');p.set_viewport_size({'width':380,'height':830});p.wait_for_timeout(350);p.screenshot(path=out/'phone.png');print('mobile',p.evaluate('document.documentElement.scrollWidth'),err);assert not err and p.evaluate('document.documentElement.scrollWidth<=380');b.close()