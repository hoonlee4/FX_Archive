import unittest
from unittest.mock import patch
import archive

class Tests(unittest.TestCase):
    def test_duration(self):
        self.assertEqual(archive.duration("PT1M20S"), 80)
        self.assertEqual(archive.duration("PT1H2M"), 3720)
    def test_urls(self):
        self.assertEqual(archive.yt_id("https://www.youtube.com/shorts/123456789ab"),"123456789ab")
        self.assertIsNone(archive.yt_id("https://evil.test/watch?v=123456789ab"))
    def test_video_validation(self):
        candidate={"snippet":{"title":"Example","publishedAt":"2026-12-30T00:00:00Z"}}
        analysis={"relevant":True,"screenObserved":True,"description":"실습", "tags":["VFX"],
            "analysis":{x:"실습" for x in archive.FIELDS},
            "segments":[{"start":i,"end":i+5,"title":"예시","detail":"화면","tip":"제안"} for i in [0,5,10]]}
        result=archive.prepare_video("123456789ab","이펙트영상",candidate,20,analysis)
        self.assertIsNotNone(result)
        analysis["segments"][1]["start"]=3
        self.assertIsNone(archive.prepare_video("123456789ab","이펙트영상",candidate,20,analysis))
        analysis["segments"][1]["start"]=5
        analysis["screenObserved"]=False
        self.assertIsNone(archive.prepare_video("123456789ab","이펙트영상",candidate,20,analysis))
    def test_no_keys(self):
        with patch.dict(archive.os.environ,{},clear=True):
            with self.assertRaises(archive.Stop):
                archive.videos({})
    def test_current_archive(self):
        archive.validate(archive.read(archive.CAT),archive.read(archive.TOOLS))

if __name__=="__main__":
    unittest.main()
