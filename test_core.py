import unittest
from camera import parse_source
from movement import Movement
from event_log import EventLog
from settings import Settings

class CoreTests(unittest.TestCase):
    def test_source(self):
        self.assertEqual(parse_source('0'),0)
        self.assertEqual(parse_source('rtsp://example/stream'),'rtsp://example/stream')
        with self.assertRaises(ValueError): parse_source('C:/videos/test.mp4')
    def test_motion_and_expiry(self):
        m=Movement(stale_seconds=2)
        obs=[{'id':1,'class':'person','bbox':(0,0,10,10)}]
        self.assertEqual(m.update(obs,now=100),[])
        self.assertEqual(obs[0]['duration'],0)
        self.assertEqual(m.update([],now=101),[])
        self.assertEqual(len(m.update([],now=102)),1)
    def test_eventlog(self):
        l=EventLog()
        l.update([{'id':3,'class':'dog'}],[],True)
        self.assertEqual(l.total,1)
        self.assertEqual(l.events[0]['event'],'entered')
    def test_settings_defaults(self):
        self.assertEqual(Settings().source,'0')

if __name__=='__main__': unittest.main()
