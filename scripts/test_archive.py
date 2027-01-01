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
    def test_registration_without_analysis(self):
        item={"id":"123456789ab","snippet":{"title":"AI Unity VFX creation","description":"Build a shader","publishedAt":"2026-12-30T00:00:00Z"},"status":{"privacyStatus":"public","embeddable":True},"contentDetails":{}}
        self.assertTrue(archive.relevant_metadata("AI영상",item))
        self.assertFalse(archive.relevant_metadata("AI영상",{**item,"snippet":{"title":"AI video generation","description":"Movie trailer"}}))
        v,t=archive.pending_video(item["id"],"AI영상",item,0)
        self.assertEqual(t["status"],"pending")
        self.assertEqual(t["segments"],[])
        self.assertEqual(v["analysis"],{})
        self.assertNotIn("duration",v)
    def test_retry_preserves_and_completes(self):
        item={"snippet":{"title":"Example","publishedAt":"2026-12-30T00:00:00Z"}}
        v,t=archive.pending_video("123456789ab","이펙트영상",item,20)
        v["analysis"]={"visual":"기존"}
        c={"videos":[v],"videoTimelines":{"123456789ab":t}}
        a={"relevant":True,"screenObserved":True,"description":"실습","tags":["VFX"],"analysis":{x:"실습" for x in archive.FIELDS},"segments":[{"start":i,"end":i+5,"title":"예시","detail":"화면","tip":"제안"} for i in [0,5,10]]}
        with patch.dict(archive.os.environ,{"GEMINI_API_KEY":"test"}), patch.object(archive,"gemini",side_effect=archive.Stop("API error")):
            self.assertEqual(archive.retry_analyses(c),1)
            self.assertEqual(c["videoTimelines"]["123456789ab"]["status"],"pending")
        with patch.dict(archive.os.environ,{"GEMINI_API_KEY":"test"}), patch.object(archive,"gemini",return_value=a):
            self.assertEqual(archive.retry_analyses(c),0)
        self.assertEqual(c["videoTimelines"]["123456789ab"]["status"],"visual")
        self.assertEqual(v["analysis"]["visual"],"기존")
        self.assertEqual(v["analysis"]["tech"],"실습")
    def test_pixel_category(self):
        self.assertIn("도트 이펙트",archive.CATEGORIES)
        def item(title,description=""):return {"snippet":{"title":title,"description":description}}
        self.assertTrue(archive.relevant_metadata("도트 이펙트",item("Pixel Art Tutorial: Explosions & VFX")))
        self.assertTrue(archive.relevant_metadata("도트 이펙트",item("How to Animate FIRE in Pixel Art")))
        self.assertFalse(archive.relevant_metadata("도트 이펙트",item("Aseprite character portrait")))
        self.assertFalse(archive.relevant_metadata("도트 이펙트",item("Unity VFX particle waterfall")))

    def test_category_rejection_logging(self):
        item={"id":"123456789ab","snippet":{"title":"After Effects Game VFX Slash","description":"sprite animation"},"status":{"privacyStatus":"public","embeddable":True}}
        self.assertIsNone(archive.candidate_rejection("2D 이펙트",item,set()))
        self.assertEqual(archive.candidate_rejection("2D 이펙트",item,{"123456789ab"}),"duplicate")
        self.assertEqual(archive.candidate_rejection("게임영상",item,set()),"irrelevant_metadata")
    def test_fallback_and_report(self):
        item={"id":"123456789ab","snippet":{"title":"After Effects Game VFX Slash","description":"sprite animation","publishedAt":"2026-12-30T00:00:00Z"},"status":{"privacyStatus":"public","embeddable":True},"contentDetails":{}}
        c={"videos":[],"videoTimelines":{}}
        with patch.dict(archive.os.environ,{"YOUTUBE_API_KEY":"test"}), patch.object(archive,"CATEGORIES",{"2D 이펙트":"query"}), patch.object(archive,"known_ids",return_value=set()), patch.object(archive,"api_candidates",side_effect=[[],[]]) as search, patch("discovery.candidates",return_value=[item]), patch.object(archive,"check_video_links"):
            archive.videos(c)
        self.assertEqual(search.call_count,2)
        self.assertEqual(c["videoCollection"]["categories"]["2D 이펙트"]["added"],1)
        self.assertEqual(c["videoTimelines"]["123456789ab"]["status"],"pending")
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
