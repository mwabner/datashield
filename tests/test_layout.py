import pandas as pd
import pytest
from datashield.layout import compile_layout,output_layout,protected_preview
from datashield.engine import transform

def rows():
    return [dict(source="age",include=True,action="bucket",target="Gruppe",position=2,width=5,prefix=3),dict(source="zip",include=True,action="prefix",target="Region",position=1,width=10,prefix=2)]
def test_layout():
    df=pd.DataFrame({"age":[54],"zip":["92318"]})
    rules,params,mapping=compile_layout(rows(),df.columns)
    out=output_layout(transform(df,rules,b"x"*32,params=params),mapping)
    assert list(out)==["Region","Gruppe"]
    assert out.iloc[0].tolist()==["92xxx","50–54"]
    assert protected_preview(df).iloc[0,0]=="••••"
def test_duplicate():
    r=rows();r[1]["target"]="Gruppe"
    with pytest.raises(ValueError): compile_layout(r,["age","zip"])
