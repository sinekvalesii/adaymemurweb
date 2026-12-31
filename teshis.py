import sys,re,collections;sys.path.insert(0,"pipeline")
from bs4 import BeautifulSoup as B
from adaymemur import http
from adaymemur.sources import iskur as k
s=(getattr(http,"session",None) or getattr(http,"oturum",None) or __import__("requests").Session)()
f=k._form(B(s.get(k.SEARCH,timeout=90).text,"html.parser"))
f["__EVENTTARGET"]="ctl04$ctlAcikIsPageCommand$CommandItem_Search";f["ctl04$ctlIlanTarihi"]="1"
d=B(s.post(k.SEARCH,data=f,timeout=120).text,"html.parser")
A=d.select("a[data-ilanno]");print(len(A))
for a in A[:4]:
    print({x:y for x,y in a.attrs.items()});print(re.sub(r"\s+"," ",str(a.find_parent("tr")))[:3000]);print("----")
t=A[0].find_parent("table");print("TH",[x.get_text(" ",strip=True) for x in t.find_all("th")])
