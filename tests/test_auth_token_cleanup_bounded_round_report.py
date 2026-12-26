from pyweb import auth_expired_token_pruning as pruning

def test_fixed_cutoff(monkeypatch):
    calls=[]
    def rounds(db,*,limit,rounds,clock,user_id):
        calls.append(clock())
        return {"deleted":2,"rounds":(2,),"cutoff":clock()}
    def count(db,*,clock,user_id):
        calls.append(clock())
        return 3
    monkeypatch.setattr(pruning,"prune_token_rounds",rounds)
    monkeypatch.setattr(pruning,"expired_token_count",count)
    stamps=iter([100,200])
    result=pruning.prune_tokens_progress(None,clock=lambda:next(stamps))
    assert calls==[100,100]
    assert result["remaining"]==3 and not result["complete"]
