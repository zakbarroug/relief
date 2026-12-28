# PDF déjà converti -> texte avec repères [page N] dans c1/textes/RE ; liste les pages riches en chiffres et en mots de quartier
import sys,re,os,glob
S='/tmp/claude-0/s/294747568125/scratchpad/'
K=re.compile(r'quartier|neighbou?rhood|bairro|parish|ward\b|suburb|estate|commune|sector|cell\b|lotissement|حي',re.I); D=re.compile(r'population|household|m[ée]nage|habitant|loyer|rent\b|revenu|income|agregado|popula[cç]',re.I)
for f in sys.argv[1:]:
    s=open(S+f,errors='ignore').read().split('\f'); n=os.path.basename(f).replace('.pdf.txt','').replace('.txt',''); o=S+f'c1/textes/RE/{n}.txt'
    open(o,'w').write(''.join(f'\n[page {i}]\n{q}' for i,q in enumerate(s,1) if q.strip())); r=[]
    for i,q in enumerate(s,1):
        k,d,c=len(K.findall(q)),len(D.findall(q)),len(re.findall(r'(?<![\d.])\d{1,3}(?:[ ,.]\d{3})+|\b\d{3,6}\b',q))
        if k>=3 and d>=1 and c>=25: r.append((c,i,k,re.sub(r'\s+',' ',(re.search(r'(?i)(tab(?:leau|le|ela)[^\n]{5,90})',q) or [None,''])[1])))
    print('##',f,len(s),'pages, riches',len(r)); 
    for c,i,k,t in sorted(sorted(r,reverse=True)[:14],key=lambda x:x[1]): print('  p',i,'nb',c,'k',k,t)
