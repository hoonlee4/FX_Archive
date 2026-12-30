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

class CalendarTests(unittest.TestCase):
    def test_calendar_merge_preserves_conflicts(self):
        import calendars
        old=[{"id":"base","title":"게임","date":"2027-01-03","category":"게임출시"}]
        rows=[{"id":"other","title":"게임","date":"2027-01-04","category":"게임출시"},
              {"id":"new","title":"다른 게임","date":"2027-01-04","category":"게임출시"}]
        merged,n,c=calendars.merge(old,rows)
        self.assertEqual((n,c),(1,1))
        self.assertEqual(merged[0],old[0])
    def test_exact_newgame(self):
        import calendars, json
        date=calendars.NOW.date().isoformat()
        rows=[{"id":"game-"+str(i),"slug":"fixture-"+str(i),"title":"테스트 "+str(i),
               "status":"published","releaseDate":date,"datePrecision":"EXACT" if i==0 else "MONTH","releaseType":"출시",
               "platforms":["PC"],"regions":["KR"]} for i in range(5)]
        wire='<script>self.__next_f.push('+json.dumps([1,json.dumps(rows,separators=(",",":"),ensure_ascii=False)])+')</script>'
        accepted,count=calendars.parse_newgame(wire)
        self.assertEqual(count,5)
        self.assertEqual(len(accepted),1)
        self.assertEqual(accepted[0]["date"],date)
    def test_wame_end_exclusive(self):
        import calendars, datetime
        start=calendars.NOW.date().replace(day=10)
        end=start+datetime.timedelta(days=4)
        text=[]
        for i in range(5):
            text.append(f"BEGIN:VEVENT\nUID:calendar-{i}@www.wame.is\nDTSTART;VALUE=DATE:{start:%Y%m%d}\nDTEND;VALUE=DATE:{end:%Y%m%d}\nSUMMARY:테스트 {i} — 팝업스토어\nURL:https://www.wame.is/ko/game/{i}\nEND:VEVENT")
        accepted,count,skipped=calendars.parse_wame("\n".join(text))
        self.assertEqual(len(accepted),5)
        self.assertEqual(accepted[0]["endDate"],(end-datetime.timedelta(days=1)).isoformat())
