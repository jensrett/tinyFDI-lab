"""Recreate the structural model and original FDT Python extension sources.
The selected MSO is found by equation membership, not enumeration order."""
import faultdiagnosistoolbox as fdt
import sympy as sym
x='p1 p2 p3 q0 q1 q2 q3 dp1 dp2 dp3'.split()
f='fV1 fV2 fV3 fT1 fT2 fT3'.split()
z='y1 y2 y3'.split()
parameters='Rv1 Rv2 Rv3 CT1 CT2 CT3'.split()
p1,p2,p3,q0,q1,q2,q3,dp1,dp2,dp3=sym.symbols(x)
fV1,fV2,fV3,fT1,fT2,fT3=sym.symbols(f)
y1,y2,y3=sym.symbols(z)
Rv1,Rv2,Rv3,CT1,CT2,CT3=sym.symbols(parameters)
rels=[(p1-p2)/Rv1-q1+fV1,(p2-p3)/Rv2-q2+fV2,p3/Rv3-q3+fV3,
      (q0-q1)/CT1-dp1+fT1,(q1-q2)/CT2-dp2+fT2,(q2-q3)/CT3-dp3+fT3,
      p1-y1,q2-y2,q0-y3,fdt.DiffConstraint('dp1','p1'),fdt.DiffConstraint('dp2','p2'),fdt.DiffConstraint('dp3','p3')]
model=fdt.DiagnosisModel(dict(type='Symbolic',x=x,f=f,z=z,parameters=parameters,rels=rels),name='Three Tank System')
if __name__=='__main__':
    model.Lint(); msos=model.MSO(); print(model.FSM(msos))
    mso=next(m for m in msos if set(m)=={0,3,4,6,7,8,9,10})
    for eq,name in [(6,'ResGen_MSO2_INT'),(4,'ResGen_MSO2_DIFF')]:
        model.SeqResGen(model.Matching([e for e in mso if e!=eq]),eq,name,language='C',batch=False)
