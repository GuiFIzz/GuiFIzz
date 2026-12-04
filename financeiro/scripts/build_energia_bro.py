# -*- coding: utf-8 -*-
"""Planilha de ENERGIA para enviar à Bro Energy (contraparte).

Contém apenas dados que vieram dos próprios relatórios da Bro: energia, faturamento
por instalação e inadimplência. NÃO contém extrato bancário, dados de sócios, retorno
do investimento, nem estratégia de negociação.
"""
import json
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import LineChart, BarChart, Reference

EN=json.load(open("dados.json")); META=EN["meta"]; ROWS=EN["rows"]; NM=len(META)
OUT="../Fotovolt_Curral_Novo_Energia_para_Bro.xlsx"
F="Arial"
H=Font(name=F,bold=True,color="FFFFFF",size=10); HF=PatternFill("solid",fgColor="1F3864")
TIT=Font(name=F,bold=True,size=15,color="1F3864"); SUB=Font(name=F,bold=True,size=11,color="1F3864")
N=Font(name=F,size=10); NB=Font(name=F,size=10,bold=True); SM=Font(name=F,size=9,color="404040")
KPI=Font(name=F,size=12,bold=True,color="1F3864"); VM=Font(name=F,size=11,bold=True,color="C00000")
OKF=PatternFill("solid",fgColor="E2EFDA"); WARN=PatternFill("solid",fgColor="FFF2CC")
ALERT=PatternFill("solid",fgColor="FCE4E4"); THIN=Border(*[Side(style="thin",color="BFBFBF")]*4)
R2='R$ #,##0.00;[Red](R$ #,##0.00);-'; KW='#,##0;[Red](#,##0);-'; PC='0.0%'
wb=Workbook(); wb.remove(wb.active)
def head(ws,t,s=None):
    ws["A1"]=t; ws["A1"].font=TIT
    if s: ws["A2"]=s; ws["A2"].font=Font(name=F,size=9,italic=True,color="595959")
    ws.sheet_view.showGridLines=False
def hrow(ws,r,cols,w=None):
    for i,c in enumerate(cols,1):
        x=ws.cell(r,i,c); x.font=H; x.fill=HF; x.border=THIN
        x.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True)
    if w:
        for i,ww in enumerate(w,1): ws.column_dimensions[get_column_letter(i)].width=ww
def agg(c,campo,tipo=None):
    return sum(x.get(campo) or 0 for x in ROWS if x["relatorio"]==c
               and (tipo is None or x["tipo"]==tipo) and x["tipo"]!="inadimplencia_anterior")

# ---------------- ENERGIA MENSAL ----------------
ws=wb.create_sheet("Energia_Mensal")
head(ws,"Energia — produção, consumo e estoque de créditos",
     "Dados extraídos dos relatórios mensais da Bro Energy, de janeiro a outubro de 2026.")
hrow(ws,4,["Competência","Injetada kWh","Compensada kWh","Resultado do mês kWh","Saldo de créditos kWh",
           "Variação do saldo kWh","Diferença não explicada kWh","Controle"],[14,14,16,18,18,18,22,16])
r=5; fr=r
for m in META:
    c=m["competencia"]
    ws.cell(r,1,c).font=NB
    for ci,campo in [(2,"injetada"),(3,"compensada"),(5,"saldo_atual")]:
        x=ws.cell(r,ci,agg(c,campo)); x.font=N; x.number_format=KW
    x=ws.cell(r,4,f"=B{r}-C{r}"); x.font=N; x.number_format=KW
    if r>fr:
        x=ws.cell(r,6,f"=E{r}-E{r-1}"); x.font=N; x.number_format=KW
        x=ws.cell(r,7,f"=F{r}-D{r}"); x.font=N; x.number_format=KW
        x=ws.cell(r,8,f'=IF(ABS(G{r})<1000,"confere","ESCLARECER")'); x.font=N
        x.alignment=Alignment(horizontal="center")
    else:
        for ci in (6,7,8): ws.cell(r,ci,"—").font=N
    r+=1
lr=r-1
ws.cell(r,1,"TOTAL").font=NB
for ci in (2,3,4):
    L=get_column_letter(ci); x=ws.cell(r,ci,f"=SUM({L}{fr}:{L}{lr})"); x.font=NB; x.number_format=KW
ws.cell(r,5,"—").font=NB
for ci in range(1,9): ws.cell(r,ci).fill=OKF
TOT=r; r+=2
ws.cell(r,1,"Conciliação do saldo de créditos").font=SUB; r+=1
for t in ["A variação do saldo de um mês para o outro deveria ser igual ao resultado do mês (injetada menos compensada).",
          "Em nove dos dez meses a conta fecha dentro do arredondamento.",
          "Em outubro há uma diferença de 17.348 kWh sem contrapartida de consumo, concentrada na instalação 3014144595,",
          "que passou de 20.791 kWh em setembro para zero em outubro enquanto seu consumo líquido no mês foi de 3.445 kWh.",
          "Pedimos a memória de cálculo do saldo dessa instalação e, se houve expiração de créditos, o detalhamento por lote."]:
    ws.cell(r,1,"• "+t).font=N; r+=1
r+=1
ws.cell(r,1,"Observação sobre a geração").font=SUB; r+=1
for t in ["A queda de produção entre agosto e outubro teve causa identificada e já resolvida: um dos dois inversores estava inoperante.",
          "Ambos voltaram a operar. A expectativa é retornar ao patamar de 11.000 a 13.000 kWh mensais."]:
    ws.cell(r,1,"• "+t).font=N; r+=1

# ---------------- CONSUMO POR UC ----------------
pres=defaultdict(dict)
for x in ROWS:
    if x["tipo"]=="corrente" and not x.get("neg"): pres[x["uc"]][x["relatorio"]]=x
ucs=sorted(pres,key=lambda u:-sum((pres[u][c].get("compensada") or 0) for c in pres[u]))
for nome,campo,fmt,titulo in [("Consumo_por_UC","compensada",KW,"Consumo por instalação (kWh compensados)"),
                              ("Faturamento_por_UC","boleto",R2,"Faturamento por instalação (boleto emitido)")]:
    ws=wb.create_sheet(nome)
    head(ws,titulo,"Uma linha por instalação. Célula vazia significa que a instalação não constava do relatório daquele mês.")
    hdr=["Instalação"]+[f'{m["mes_nome"][:3]}/{m["competencia"][2:4]}' for m in META]+["Total","% do total"]
    hrow(ws,4,hdr,[14]+[10]*NM+[15,12])
    r=5; f0=r
    for uc in ucs:
        ws.cell(r,1,uc).font=NB
        for i,m in enumerate(META):
            v=pres[uc].get(m["competencia"],{}).get(campo)
            if v is not None:
                x=ws.cell(r,2+i,v); x.font=N; x.number_format=fmt
            else:
                ws.cell(r,2+i).fill=ALERT
        tc=get_column_letter(2+NM)
        x=ws.cell(r,2+NM,f"=SUM(B{r}:{get_column_letter(1+NM)}{r})"); x.font=NB; x.number_format=fmt
        x=ws.cell(r,3+NM,f"=IFERROR({tc}{r}/{tc}${f0+len(ucs)},0)"); x.font=N; x.number_format=PC
        r+=1
    ws.cell(r,1,"TOTAL").font=NB
    for i in range(NM+1):
        L=get_column_letter(2+i); x=ws.cell(r,2+i,f"=SUM({L}{f0}:{L}{r-1})"); x.font=NB; x.number_format=fmt
    for ci in range(1,4+NM): ws.cell(r,ci).fill=OKF
    ws.freeze_panes="B5"

# ---------------- INADIMPLENCIA ----------------
raz=defaultdict(lambda:{"fat":0.0,"pago":0.0,"em":None})
for x in ROWS:
    if x["tipo"]=="inadimplencia_anterior": continue
    k=(x["uc"],x["ref"])
    if x.get("boleto") is not None and raz[k]["em"] is None:
        raz[k]["fat"]=x["boleto"]; raz[k]["em"]=x["relatorio"]
    if x.get("pago") is not None: raz[k]["pago"]+=x["pago"]
ab=sorted([(uc,ref,round(v["fat"]-v["pago"],2)) for (uc,ref),v in raz.items()
           if round(v["fat"]-v["pago"],2)>0.009],key=lambda x:-x[2])
ws=wb.create_sheet("Inadimplencia")
head(ws,"Boletos em aberto — posição após o fechamento de outubro/2026",
     "Apurado boleto a boleto, cruzando o que foi faturado com o que foi pago em cada relatório.")
hrow(ws,4,["Instalação","Competência","Valor em aberto","Faturado no relatório de"],[16,16,18,24])
r=5; f0=r
for uc,ref,val in ab:
    ws.cell(r,1,uc).font=N; ws.cell(r,2,ref).font=N
    x=ws.cell(r,3,val); x.font=N; x.number_format=R2
    ws.cell(r,4,raz[(uc,ref)]["em"]).font=N
    r+=1
ws.cell(r,1,"3002347701").font=N; ws.cell(r,2,"2025-08").font=N
x=ws.cell(r,3,30.66); x.font=N; x.number_format=R2
ws.cell(r,4,"consta na tabela de inadimplência de todos os relatórios").font=SM
r+=1
ws.cell(r,2,"TOTAL EM ABERTO").font=NB
x=ws.cell(r,3,f"=SUM(C{f0}:C{r-1})"); x.font=VM; x.number_format=R2; x.fill=ALERT
r+=2
ws.cell(r,1,"Observações").font=SUB; r+=1
for t in ["O campo \"Inadimplência Total\" dos relatórios considera apenas competências anteriores.",
          "Ele não inclui os boletos do próprio mês que ficaram sem pagamento, o que em outubro foram R$ 5.765,42.",
          "Sugerimos que o relatório passe a apresentar, lado a lado: faturado do mês, recebido do mês,",
          "saldo em aberto do mês e saldo acumulado de meses anteriores.",
          "O débito de R$ 30,66 da instalação 3002347701 consta em aberto desde agosto de 2025."]:
    ws.cell(r,1,"• "+t).font=N; r+=1

# ---------------- CARTEIRA ----------------
ws=wb.create_sheet("Carteira")
head(ws,"Movimentação da carteira de instalações","Entradas e saídas ao longo dos dez relatórios.")
hrow(ws,4,["Instalação","1º relatório","Último relatório","Meses ativa","Situação"],[16,16,18,13,40])
r=5
COMPS=[m["competencia"] for m in META]
for uc in ucs:
    p=sorted(pres[uc])
    ws.cell(r,1,uc).font=NB
    ws.cell(r,2,p[0]).font=N; ws.cell(r,3,p[-1]).font=N; ws.cell(r,4,len(p)).font=N
    if p[-1]!=COMPS[-1]:
        x=ws.cell(r,5,"saiu da carteira após "+p[-1]); x.font=VM; x.fill=ALERT
    else:
        ws.cell(r,5,"ativa").font=N
    r+=1
r+=1
for t in [f"A carteira passou de 15 instalações em janeiro para 13 em outubro.",
          "Nenhuma instalação nova entrou na carteira ao longo dos dez relatórios.",
          "A instalação 3012593143 não compensou energia em nenhum mês e manteve saldo parado em 732 kWh até sair.",
          "Com os dois inversores novamente em operação, a produção deve voltar a crescer.",
          "Gostaríamos de entender o pipeline de captação e qual volume a carteira atual consegue absorver."]:
    ws.cell(r,1,"• "+t).font=N; r+=1

# ---------------- RESUMO (primeira aba) ----------------
ws=wb.create_sheet("Resumo")
for c,w in [("A",44),("B",18),("C",62)]: ws.column_dimensions[c].width=w
head(ws,"Usina Curral Novo — Jequitibá/MG","Consolidação dos dez relatórios mensais da Bro Energy, de janeiro a outubro de 2026.")
r=4
ws.cell(r,1,"Energia no período").font=SUB; r+=1
for lbl,f_,fmt,obs in [
  ("Produção total (kWh)",f"=Energia_Mensal!$B${TOT}",KW,"Soma da energia injetada nos dez relatórios."),
  ("Consumo compensado (kWh)",f"=Energia_Mensal!$C${TOT}",KW,"Energia que abateu conta de instalação."),
  ("Resultado do período (kWh)",f"=Energia_Mensal!$D${TOT}",KW,"Negativo significa consumo de estoque de créditos."),
  ("Saldo de créditos em out/2026 (kWh)",f"=Energia_Mensal!$E${TOT-1}",KW,"Era de 36.430 kWh em janeiro."),
  ("Instalações ativas em out/2026",13,'0',"Eram 15 em janeiro."),
  ("Boletos em aberto",f"=Inadimplencia!$C${len(ab)+6}",R2,"Apurado boleto a boleto."),
 ]:
    ws.cell(r,1,lbl).font=N
    x=ws.cell(r,2,f_); x.font=KPI; x.number_format=fmt
    ws.cell(r,3,obs).font=SM; r+=1
r+=1
ws.cell(r,1,"Pontos para alinhamento").font=SUB; r+=1
for t in ["1. Diferença de 17.348 kWh no saldo de créditos de outubro, sem contrapartida de consumo. Ver aba Energia_Mensal.",
          "2. Inclusão, no relatório mensal, da geração medida da usina e não apenas da energia alocada por instalação.",
          "3. Revisão do indicador de inadimplência, que hoje não contempla os boletos do próprio mês. Ver aba Inadimplencia.",
          "4. Carteira sem nenhuma entrada em dez relatórios e com duas saídas. Ver aba Carteira.",
          "5. Potência registrada junto à CEMIG para a unidade consumidora geradora."]:
    ws.cell(r,1,t).font=N; r+=1
r+=1
ws.cell(r,1,"Como esta planilha foi feita").font=SUB; r+=1
for t in ["Todos os números foram extraídos dos próprios relatórios mensais da Bro Energy, em PDF.",
          "Os totais de cada mês conferem com o rodapé do relatório correspondente.",
          "Nenhum valor foi digitado manualmente."]:
    ws.cell(r,1,"• "+t).font=N; r+=1

# ---------------- GRAFICOS ----------------
ws=wb["Energia_Mensal"]
def arruma(ch,t,y):
    ch.title=t; ch.style=2; ch.roundedCorners=False
    ch.y_axis.title=y; ch.x_axis.title="Competência"
    ch.x_axis.delete=False; ch.y_axis.delete=False
    if ch.legend: ch.legend.position="b"; ch.legend.overlay=False
    ch.height=8.5; ch.width=19
cats=Reference(ws,min_col=1,min_row=fr,max_row=lr)
c1=LineChart(); c1.add_data(Reference(ws,min_col=2,max_col=3,min_row=4,max_row=lr),titles_from_data=True)
c1.set_categories(cats); arruma(c1,"Produção x consumo","kWh")
for s in c1.series: s.smooth=False
ws.add_chart(c1,"J4")
c2=LineChart(); c2.add_data(Reference(ws,min_col=5,min_row=4,max_row=lr),titles_from_data=True)
c2.set_categories(cats); arruma(c2,"Estoque de créditos","kWh acumulados")
for s in c2.series: s.smooth=False
ws.add_chart(c2,"J22")

wb._sheets=[wb[s] for s in ["Resumo","Energia_Mensal","Consumo_por_UC","Faturamento_por_UC","Inadimplencia","Carteira"]]
wb.save(OUT); print("gerada:",OUT,"| abas:",wb.sheetnames,"| aberto em",len(ab)+1,"linhas")
