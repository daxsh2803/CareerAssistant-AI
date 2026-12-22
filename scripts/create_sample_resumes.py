"""Generate five clearly fictional, text-readable resume test fixtures (PyMuPDF)."""
import pymupdf
from backend.jobs import ROOT
SAMPLES=[('Avery Data','Data Analytics','Python, SQL, Excel, Pandas, Power BI','Retail reporting dashboard','Built a Python and SQL pipeline and visualized weekly sales in Power BI.','Foundations of Data Analytics'),('Morgan ML','Machine Learning','Python, Machine Learning, scikit-learn, PyTorch','Classification coursework','Trained a classifier using scikit-learn and compared validation metrics.','Introduction to Machine Learning'),('Jordan Web','Frontend Development','HTML, CSS, JavaScript, React, Git','Student project portal','Implemented responsive React components, forms and navigation.','Web Development Foundations'),('Riley Security','Cybersecurity','Networking, Linux, Wireshark, Security Monitoring','Network traffic laboratory','Reviewed sample packet captures in a controlled course lab.','Networking Fundamentals'),('Casey Beginner','Software Development','Programming, Git, Problem Solving','Programming exercises','Completed introductory programming and version-control exercises.','Introductory Computing')]
if __name__=='__main__':
 folder=ROOT/'data/sample_resumes';folder.mkdir(exist_ok=True,parents=True)
 for i,(name,interest,skills,project,desc,cert) in enumerate(SAMPLES,1):
  doc=pymupdf.open();page=doc.new_page(width=595,height=842)
  page.insert_text((50,58),name,fontsize=23,fontname='hebo',color=(.08,.25,.22));page.insert_text((50,81),f'{name.lower().replace(" ",".")}@example.com | Fictional demonstration resume',fontsize=10)
  y=119
  sections=[('CAREER INTEREST',interest),('EDUCATION','B.Tech, Fictional Institute of Technology | Second-year student'),('TECHNICAL SKILLS',skills),('ACADEMIC PROJECT',project+'\n'+desc),('CERTIFICATIONS',cert+' (fictional coursework fixture)'),('EXPERIENCE','No professional experience reported.')]
  for heading,body in sections:
   page.insert_text((50,y),heading,fontsize=10,fontname='hebo',color=(.09,.42,.39));y+=17
   box=pymupdf.Rect(50,y,545,y+57); result=page.insert_textbox(box,body,fontsize=11,fontname='helv',lineheight=1.3);assert result>=0
   y+= (57-result)+20
  page.insert_text((50,795),'SYNTHETIC TEST DATA — not a real person or credential.',fontsize=9,color=(.3,.3,.3));path=folder/f'{i:02d}_{interest.lower().replace(" ","_")}.pdf';doc.save(path);doc.close()
  with pymupdf.open(path) as check:assert name in check[0].get_text() and project in check[0].get_text()
 print('Five readable fictional sample PDFs created.')
