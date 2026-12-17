"""Additional product-based disagreements, outside the original five leaders."""
from panel import read,save,key
cases={
('0001559865','2021'):('878–881,1103,1262','Puerto Rico transactions benefited from stimulus while mobile payments grew. Check volume after support expires.','הסיוע הממשלתי תמך בהיקף העסקאות בפוארטו ריקו לצד גידול בתשלומים בנייד. יש לבדוק את היקף העסקאות אחרי תום הסיוע.'),
('0000096271','2022'):('1026–1028','Of $119m higher quarterly electric revenue, $43m reflected fuel recovery, $39m base rates and usage and $20m recovery on retired assets.','מתוך עלייה של 119 מיליון דולר בהכנסות הרבעוניות מחשמל, 43 מיליון נבעו מהחזר דלק, 39 מיליון מתעריף בסיס וצריכה ו־20 מיליון מהחזר על נכסים שהוצאו משימוש.')}
source={key(r):r for r in read('../../cycle-19/inputs.csv')}
out=[]
for t in read('../../cycle-21/ledger.csv',781):
    k=key(t)
    if k not in cases:continue
    lines,en,he=cases[k]
    a=source[k]
    assert t['q3_url']==a['url'] and t['q3_date']==a['filed']<=t['decision'] and a['accepted'][:10]<=t['decision']
    out.append({z:t[z] for z in 'id year name sector q3_url q3_date decision pressure actual severe'.split()}|dict(acc=a['acc'],accepted=a['accepted'],note_url=a['url'],note_accepted=a['accepted'],reader_time='2026-12-15 15:59 UTC',en=en,he=he,lines=lines))
assert len(out)==2 and set(map(key,out)).isdisjoint(set(map(key,read('additional.csv')+read('context.csv'))))
save('extra.csv',out)
