from pyweb.ai_retrieval_rank_fusion import ranking_inventory, rank_positions, rank_source_counts, rank_consensus, fuse_consensus, rank_overlap, rank_pairwise_overlap, rank_best_positions, fusion_report, fusion_authorized

def test_ranking_inventory():
    assert ranking_inventory([['a'],['b']])==(('a',),('b',))


def test_rank_positions():
    assert rank_positions([['a','b'],['b']])['b']=={0:2,1:1}


def test_rank_source_counts():
    assert rank_source_counts([['a'],['a']])=={'a':2}


def test_rank_consensus():
    assert rank_consensus([['a','b'],['b']])==('b',)


def test_fuse_consensus():
    assert fuse_consensus([['a','b'],['b']])[0]['id']=='b'


def test_rank_overlap():
    assert rank_overlap(['a','b'],['b'])==.5


def test_rank_pairwise_overlap():
    assert rank_pairwise_overlap([['a'],['a']])=={(0,1):1.0}


def test_rank_best_positions():
    assert rank_best_positions([['a','b'],['b']])['b']==1


def test_fusion_report():
    assert fusion_report([['a'],['a']])['results'][0]['ranks']=={0:1,1:1}


def test_fusion_authorized():
    assert fusion_authorized([['a','b']],actor=1,authorize=lambda u,k:k=='b')[0]['id']=='b'
