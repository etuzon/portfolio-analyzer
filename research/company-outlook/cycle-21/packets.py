from predict import *
from cvm_focus import root,load,ThreadPoolExecutor
root.mkdir(exist_ok=True,parents=True)
with ThreadPoolExecutor(4)as pool:
 out=[]
 for r in pool.map(load,'121390 134617 126165 121564 134933 126382 135247 121702 121640 134477 121844 134382 122152 135169 121493 134464'.split()):
  out.append(r);save('checks.csv',out);print(r['doc'],r['result'],flush=True)
