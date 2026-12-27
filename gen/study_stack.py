"""Insert a study stack into a temporary copy. Leave the production geometry alone."""
from pathlib import Path

# JLC04161H-2116, nominal. The RF screen uses a homogeneous prepreg above L2.
LAYERS = (("F.Cu",.035),("dielectric 1",.1164),("In1.Cu",.0152),
          ("dielectric 2",1.265),("In2.Cu",.0152),("dielectric 3",.1164),("B.Cu",.035))

def with_stack(pcb):
    source=Path(pcb).read_text()
    assert "(stackup" not in source and source.count("(setup")==1
    stack=["(stackup"]
    for name,thickness in LAYERS:
        if name.endswith(".Cu"):
            kind='(type "copper")'
        else:
            typ="core" if name=="dielectric 2" else "prepreg"
            kind=f'(type "{typ}") (material "FR4") (epsilon_r 4.16) (loss_tangent 0.018)'
        stack.append(f' (layer "{name}" {kind} (thickness {thickness}))')
    return source.replace('(setup','(setup\n'+'\n'.join(stack)+')\n',1)
