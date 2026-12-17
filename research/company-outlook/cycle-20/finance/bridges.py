"""After-the-fact sensitivities in millions. No new predictive claims."""
from predict import load,save
from check import annuals
from datetime import date
import csv
from pathlib import Path
def main():
    rows=[]
    def add(issuer,source,metric,value):
        rows.append(dict(issuer=issuer,source=source,diagnostic=metric,value=value))
    q3,r=261.261,2028.950
    prv,s=126.675,1550.328
    for tag,v in {
        'YoY pp as filed':100*(q3/r-prv/s),
        'YoY pp remove credits both years':100*((q3-151.1)/r-(prv-63.5)/s),
        'YoY pp remove net disclosed operating effects':100*((q3-124.8)/r-(prv-(63.5-23.9-2.3))/s),
        'annual YoY pp':100*(396.964/7814.046-714.563/7252.524),
        'annual YoY pp before equity':100*((396.964+11.346)/7814.046-(714.563+5.584)/7252.524),
        'Q1 2021 YoY pp':100*(-18.95/1491.077-166.723/1636.746),
        'annual profit shortfall':(714.563/7252.524-.005)*7814.046-396.964,
        'zero incremental churn price rise to avoid event':((714.563/7252.524-.005)*7814.046-396.964)/(1.005-714.563/7252.524),
        'CVM gross profit per kg 2020':2381.046/1986.9,
        'CVM gross profit per kg 2021':2201.985/1702.9,
        'prior gross per kg on lost volume':2381.046*(1702.9/1986.9-1),
        'new gross per kg on actual volume':2201.985-2381.046*1702.9/1986.9
    }.items():add('MDIA3','M0 pp7–9 M1 pp15+33 CVM accounts 3.01 3.03 3.04.06 3.05',tag,v)
    add('CAMT','CA pp107–108','pro forma sales change %',100*(334.03/349.879-1))
    add('CAMT','CA pp107–108 CB p90','FY24 sales increase vs FY23 pro forma %',100*(429.234/334.03-1))
    add('NVMI','NA p121','product gross profit delta',(405.037-163.981)-(464.152-191.402))
    add('NVMI','NA p121','service gross profit delta',(112.885-60.764)-(106.577-62.357))
    add('NVMI','NA p121 N4 operations','gross movement old base pp',100*(293.177/517.922-322.396/570.729))
    add('NVMI','NA p120','cash plus short deposits less principal',107.574+119.85-200)
    for y,a,net in [(22,.738,67.36),(23,5.227,93.632),(24,9.243,65.459)]:
        add("KRNT","K2023 K2024 note 2x and balance sheets","allowance % gross FY"+str(y),100*a/(a+net))
    assert round(.738+5.152-.663,3)==5.227 and round(5.227+4.299-.283,3)==9.243
    add('KRNT','K2021 20-F cash','FY21 audited cash',53.644-14.477)
    add('KRNT','K9 K2024 consolidated cash','FY24 cash after lease builds and PP&E',48.725-4.394-10.746)
    add('KRNT','K9 K2024 consolidated cash','FY24 cash less AR inflow',48.725-4.394-10.746-28.173)
    add('KRNT','K9 K2024 consolidated cash','FY24 funding after share repurchases',48.725-4.394-10.746-84.055)
    add('KRNT','K2023 note 2x','FY23 YoY pp ex full FY23 provision',100*((-87.531+5.152)/219.786+69.882/271.518))
    for y,m,h,b in [(22,13.9,5.9,19.2),(23,14.9,.9,12.9),(24,10.2,.4,7.9)]:
        add('ORL','B8i p65 and B9 p64','FY'+str(y)+' pre-settlement USD/bbl',m+h)
        add('ORL','B8i p65 and B9 p64','FY'+str(y)+' pre-settlement less benchmark',m+h-b)
    add('ORL','B3 p16','Q3 reported hedge gain less settlement loss basis',79-(-107))
    add('ORL','B3 p16+27','Q3 YoY pp after subtracting current hedge timing only',100*((360.597-186)/3037.791-78.146/1782.082))
    save('sensitivities.csv',rows)
if __name__=='__main__':main()

def check_brazil():
    import zipfile,io
    path=Path('../.work/dfp_cia_aberta_2021.zip')
    with zipfile.ZipFile(path) as z:
        name=next(n for n in z.namelist()if 'DRE_con' in n)
        with z.open(name) as f:
            entries=[r for r in csv.DictReader(io.TextIOWrapper(f,encoding='latin1'),delimiter=';')if r['CNPJ_CIA']=='07.206.816/0001-15' and r['CD_CONTA'] in ('3.01','3.03','3.04.06','3.05') and int(r['VERSAO'])==1]
    assert len(entries)==8
    save('cvm_rows.csv',entries)
if __name__=='__main__' and Path('../.work/dfp_cia_aberta_2021.zip').is_file():check_brazil()
