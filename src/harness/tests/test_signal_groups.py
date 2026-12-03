from harness.signal_groups import group_report


def record(controls, r2=.99, status='ok'):
    return {'status':status,'result':{'net_of':controls,'results':[{'variable':'V1','net_of_r2':r2}],'spec_hash':'hash'}}


def test_copy_report_defers_without_promoting_all_members():
    claim={'claims':[{'variable':'V2','direction':'positive'}]}
    out=group_report(claim,{'results':[record(['V2'])]})
    assert out['standalone_associations']==[]
    assert out['deferred_individual_attributions']==['V2']
    assert out['groups'][0]['members']==['V1','V2']
    assert out['groups'][0]['supported_representatives']==['V2']
    assert not out['groups'][0]['individual_effects_identified']
    assert claim['claims']==[{'variable':'V2','direction':'positive'}]


def test_no_group_from_multiple_r_squared_or_rejected_or_weak():
    claim={'claims':[{'variable':'V1'}]}
    for entry in [record(['V2','V3']),record(['V2'],.89),record(['V2'],status='rejected')]:
        out=group_report(claim,{'results':[entry]})
        assert not out['groups'] and out['standalone_associations']==claim['claims']


def test_no_resurrection_without_retained_support():
    assert not group_report({'claims':[]},{'results':[record(['V2'])]})['groups']
