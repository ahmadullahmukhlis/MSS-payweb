"""Playwright browser matrices and isolated concurrent user contexts."""
from contextlib import contextmanager,ExitStack
from .dusk import Browser
from .http_client import _origin
@contextmanager
def sessions(base_url,*,engine="chromium",users=2,headless=True,timeout_ms=10000):
    base=_origin(base_url)
    if engine not in ("chromium","firefox","webkit") or type(users) is not int or not 1<=users<=8 or type(headless) is not bool or type(timeout_ms) is not int or not 100<=timeout_ms<=120000:raise ValueError("Invalid browser settings")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p,ExitStack() as stack:
        browser=getattr(p,engine).launch(headless=headless)
        stack.callback(browser.close)
        result=[]
        for _ in range(users):
            context=browser.new_context()
            stack.callback(context.close)
            context.set_default_timeout(timeout_ms)
            result.append(Browser(context.new_page(),base))
        yield tuple(result)

def browser_engines(engines):
    if not isinstance(engines,(list,tuple)) or not 1<=len(engines)<=3 or any(not isinstance(e,str) or e not in ('chromium','firefox','webkit') for e in engines) or len(set(engines))!=len(engines):raise ValueError('Invalid browser matrix')
    return tuple(engines)

def scenario_names(scenarios):
    if not isinstance(scenarios,dict) or not 1<=len(scenarios)<=100 or any(not isinstance(k,str) or not k.strip() or len(k)>120 or any(ord(c)<32 or ord(c)==127 for c in k) or not callable(v) for k,v in scenarios.items()):raise ValueError('Invalid scenario registry')
    return tuple(scenarios)

def run_scenario(browser,scenario):
    from .orm_tools import sync_call
    if not callable(scenario):raise TypeError('Expected scenario')
    return sync_call(scenario,browser)

def run_scenarios(browser,scenarios):
    names=scenario_names(scenarios)
    snapshot=dict(scenarios)
    return {name:run_scenario(browser,snapshot[name]) for name in names}

def run_user_scenarios(browsers,scenario):
    if not isinstance(browsers,(list,tuple)) or not 1<=len(browsers)<=8:raise ValueError('Invalid users')
    if not callable(scenario):raise TypeError('Expected scenario')
    if len({id(b) for b in browsers})!=len(browsers):raise ValueError('Duplicate browser context')
    return tuple(run_scenario(b,scenario) for b in browsers)

def matrix_plan(engines,scenarios):
    return tuple((engine,name) for engine in browser_engines(engines) for name in scenario_names(scenarios))

def run_matrix(base_url,engines,scenarios,*,headless=True,timeout_ms=10000):
    plan=matrix_plan(engines,scenarios)
    scenarios=dict(scenarios)
    results={}
    for engine,name in plan:
        with sessions(base_url,engine=engine,users=1,headless=headless,timeout_ms=timeout_ms) as browsers:
            results[(engine,name)]=run_scenario(browsers[0],scenarios[name])
    return results

def matrix_summary(results):
    if not isinstance(results,dict):raise TypeError('Expected results')
    return {'total':len(results),'passed':sum(v is True for v in results.values()),'failed':sum(v is not True for v in results.values())}

def matrix_require_pass(results):
    summary=matrix_summary(results)
    if not summary['total'] or summary['failed']:raise AssertionError('Browser matrix did not pass')
    return summary

def matrix_select(results,engine):
    if not isinstance(results,dict):raise TypeError('Expected results')
    browser_engines([engine])
    return {name:value for (browser,name),value in results.items() if browser==engine}
