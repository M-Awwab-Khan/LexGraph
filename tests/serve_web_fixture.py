"""Explicit synthetic browser-test service, never enabled by production requests."""
from http.server import ThreadingHTTPServer
from src.api.application import Application
from src.api.__main__ import handler_for
from src.graph import GraphSnapshot
from tests.test_graph_queries import fixture_data
from tests.test_generation import service,Model,V


def factory(collection,panel):
    checker=Model({'decisions':[
        {'claim_index':0,'supported':True,'uncertain':False,'rationale':'Synthetic fixture'},
        {'claim_index':1,'supported':False,'uncertain':False,'rationale':'Synthetic fixture rejection'}]})
    adapter,_,_=service({'abstained':False,'claims':[
        {'text':'SYNTHETIC supported claim','citations':[V]},
        {'text':'SYNTHETIC withheld claim','citations':[V]}]},checker=checker)
    return adapter


if __name__=='__main__':
    ThreadingHTTPServer(('127.0.0.1',18000),handler_for(Application(
        loader=lambda c:{'snapshot':GraphSnapshot(fixture_data())},answer_factory=factory))).serve_forever()
