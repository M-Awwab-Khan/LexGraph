"""Synthetic local API contracts: no source artifacts, database or provider calls."""
import json
from threading import Thread
from http.server import ThreadingHTTPServer
from urllib.request import Request,urlopen
from urllib.error import HTTPError
import pytest
from src.api.application import Application,BusyError,validate_request
from src.api.__main__ import handler_for
from src.graph import GraphSnapshot
from tests.test_graph_queries import fixture_data,P


def application():
    return Application(loader=lambda c:{'snapshot':GraphSnapshot(fixture_data())})


@pytest.mark.parametrize('data',[{'question':''},{'question':'x','as_of':'2025-02-30'},
 {'question':'x','collection':[]},{'question':'x','node':'not-allowed'}, {'question':'x'*4001},[]])
def test_invalid_answers_are_rejected_before_loading_models(data):
    app=application()
    with pytest.raises(ValueError):app.answer(data)
    assert app.services=={} and app.panels=={}


def test_browsing_does_not_initialize_models_and_never_extrapolates():
    app=application();catalog=app.catalog('historical')
    assert catalog['items'] and not app.services
    out=app.graph('article',{'collection':'historical','node':P,'as_of':'2030-01-01'})
    assert out['status']=='unknown' and out['version'] is None
    history=app.graph('history',{'collection':'historical','node':P,'as_of':'2017-01-07'})
    assert history['items'] and not app.services
    assert any(i['relative_to_as_of']=='future' for i in history['items'])


def test_projection_retains_withheld_claims_but_not_provider_payloads():
    class Service:
        def answer(self,request):
            assert request['as_of'] is None
            return {'status':'ok','as_of':'2017-01-07','assumed_date':True,
              'claims':[],'rejected_claims':[{'text':'SYNTHETIC withheld','flags':[{'kind':'unsupported'}]}],
              'raw_generation':{'token':'SECRET'},'generation_prompt':'SECRET','support_audit':{'raw_support':'SECRET'},
              'supplied_context':[],'answer':'No supported evidence.'}
    app=Application(loader=lambda c:{},answer_factory=lambda c,p:Service())
    result=app.answer({'question':'Synthetic'})
    assert result['rejected_claims'][0]['text']=='SYNTHETIC withheld' and result['assumed_date']
    assert 'SECRET' not in json.dumps(result)
    app.answer_lock.acquire()
    try:
        with pytest.raises(BusyError):app.answer({'question':'Synthetic'})
    finally:app.answer_lock.release()


def test_factory_failure_releases_model_lock():
    def failure(*args):raise RuntimeError('Private error')
    app=Application(loader=lambda c:{},answer_factory=failure)
    with pytest.raises(RuntimeError):app.answer({'question':'Synthetic'})
    assert app.answer_lock.acquire(blocking=False)
    app.answer_lock.release()


def test_unknown_coverage_returns_abstention_with_no_model_calls():
    from tests.test_generation import service
    adapter,generator,checker=service({'abstained':False,'claims':[]},
        result={'status':'unknown','as_of':'2030-01-01','evidence_ids':[],'items':[]})
    app=Application(loader=lambda c:{},answer_factory=lambda c,p:adapter)
    result=app.answer({'question':'Synthetic future coverage','as_of':'2030-01-01'})
    assert result['abstained'] and result['as_of']=='2030-01-01'
    assert not result['claims'] and not result['evidence']
    assert not generator.calls and not checker.calls


def test_http_validation_origin_and_error_sanitization():
    app=application();server=ThreadingHTTPServer(('127.0.0.1',0),handler_for(app))
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    base=f'http://127.0.0.1:{server.server_port}'
    try:
        assert json.load(urlopen(base+'/health'))=={'status':'ok'}
        assert json.load(urlopen(base+'/history?node='+P+'&collection=historical&as_of=2017-01-07'))['items']
        for headers,body,status in [({'Content-Type':'text/plain'},b'{}',415),
           ({'Content-Type':'application/json','Origin':'https://untrusted.example'},b'{}',403),
           ({'Content-Type':'application/json'},b'{broken',400),
           ({'Content-Type':'application/json'},b'x'*17000,413)]:
            with pytest.raises(HTTPError) as exc:urlopen(Request(base+'/answer',data=body,headers=headers))
            assert exc.value.code==status
        with pytest.raises(HTTPError) as exc:urlopen(base+'/catalog?collection=invalid')
        assert exc.value.code==400
        with pytest.raises(HTTPError) as exc:urlopen(base+'/article?node='+P+'&as_of=bad')
        assert exc.value.code==400
    finally:server.shutdown();server.server_close();thread.join()
