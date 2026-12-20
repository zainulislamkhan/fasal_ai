"""Focused safety and data-integrity regression tests; no actual pesticide prices."""
import unittest
from datetime import datetime, timedelta, date
from unittest.mock import Mock, patch
from agents import weather_agent as w, cost_calculator as c, vision_agent as v, treatment_agent as t
from config import normalize_label
from test_app import photo

VISION={"crop":"Wheat","disease_key":"wheat_rust","growth_stage":"Heading"}
NOW=datetime(2026,12,20,10,30,tzinfo=w.ZONE)
CURRENT={"temperature_2m":22,"relative_humidity_2m":70,"wind_speed_10m":6,"wind_gusts_10m":9,"precipitation":0,"is_day":1}
def forecast(**overrides):
    cur=CURRENT|overrides
    return {"fetched_at":NOW.isoformat(),"current":cur,"hourly":[cur|{"time":(NOW.replace(minute=0)+timedelta(hours=i)).isoformat(),"precipitation_probability":0} for i in range(1,8)]}

class SafetyTests(unittest.TestCase):
    def test_suitable_and_label_gate(self):
        r=w.screen(VISION,forecast(),NOW)
        self.assertEqual(r["status"],"suitable")
        self.assertIn("No product selected",r["caution_en"])
    def test_weather_hazards(self):
        for overrides in [{"wind_speed_10m":0},{"wind_speed_10m":12},{"wind_gusts_10m":20},{"temperature_2m":31},{"temperature_2m":27,"relative_humidity_2m":30},{"precipitation":1},{"is_day":0}]:
            with self.subTest(overrides=overrides):
                self.assertEqual(w.screen(VISION,forecast(**overrides),NOW)["status"],"postpone")
    def test_later_and_rain_probability(self):
        f=forecast()
        f["hourly"][0]["precipitation_probability"]=60
        r=w.screen(VISION,f,NOW)
        self.assertEqual(r["status"],"later")
        self.assertIn("Rain",r["reasons_en"][0])
    def test_stale_missing_and_gapped_forecast(self):
        for f in [{},{"fetched_at":(NOW-timedelta(hours=2)).isoformat()},forecast()]:
            if "hourly" in f: f["hourly"].pop(1)
            self.assertEqual(w.screen(VISION,f,NOW)["status"],"insufficient")
    def test_weather_overrides_for_no_diagnosis_or_viral(self):
        for override,status in [({"is_healthy":True},"not_indicated"),({"needs_clearer_photo":True},"unconfirmed"),({"api_failed":True},"unconfirmed"),({"disease_key":"wheat_barley_yellow_dwarf"},"no_curative_spray")]:
            self.assertEqual(w.screen(VISION|override,forecast(),NOW)["status"],status)
    def test_parse_current_hourly_units_and_null(self):
        fields=w.FIELDS
        times=[(NOW.replace(minute=0)+timedelta(hours=i)).replace(tzinfo=None).isoformat() for i in range(1,8)]
        sample=CURRENT|{"precipitation_probability":0}
        units={"temperature_2m":"°C","relative_humidity_2m":"%","wind_speed_10m":"km/h","wind_gusts_10m":"km/h","precipitation":"mm","precipitation_probability":"%"}
        data={"current":CURRENT|{"time":NOW.replace(tzinfo=None).isoformat()},"current_units":units,"hourly_units":units,
              "hourly":{"time":times}|{f:[sample[f]]*7 for f in fields}}
        parsed=w.parse_forecast(data,NOW)
        self.assertEqual(w.screen(VISION,parsed,NOW)["status"],"suitable")
        data["hourly"]["relative_humidity_2m"][1]=None
        self.assertEqual(w.screen(VISION,w.parse_forecast(data,NOW),NOW)["status"],"insufficient")
    def test_photo_quality_gate_and_strict_schema(self):
        for quality,match,key,score,status in [("poor","matches","wheat_rust",99,"unclear"),("usable","mismatch","wheat_rust",99,"unclear"),("usable","matches","tomato_healthy",99,"failed"),("usable","matches","wheat_rust",101,"failed"),("usable","matches","wheat_rust",True,"failed")]:
            import json
            content=json.dumps({"disease_key":key,"confidence":score,"image_quality":quality,"crop_match":match})
            response=Mock(status_code=200);response.json.return_value={"choices":[{"message":{"content":content}}]}
            with patch.object(v,"get_secret",side_effect=lambda k:"dummy" if k in ("GROQ_API_KEY","ROBOFLOW_API_KEY") else ""),patch.object(v.requests,"post",return_value=response) as post:
                result=v.analyze_image(photo(),"Wheat")
                self.assertTrue(result["api_failed"] if status=="failed" else result["needs_clearer_photo"])
                if status=="unclear": self.assertEqual(post.call_count,1)
        self.assertEqual(normalize_label("unhealthy","Wheat"),"unknown_disease")
    def test_llm_cannot_inject_new_advice(self):
        for bad in [{"steps":["Invented pesticide"]},{"order":[0,0,2]},{"order":[False,1,2]},{"order":[2,1,0],"spray":"Invented"}]:
            self.assertIsNone(t._validate_order(bad,3))
        self.assertEqual(t._validate_order({"order":[2,1,0]},3),[2,1,0])
    def test_cost_calculation_with_synthetic_reviewed_fixture(self):
        r={"crop":"Wheat","disease_key":"wheat_rust","growth_stages":["Heading"],"approved":True,
          "product":"TEST ONLY","formulation":"TEST ONLY","registration_id":"TEST","reviewer":"TEST","label_reference":"TEST","quote_reference":"TEST","locality":"Multan",
          "review_date":"2026-12-10","price_date":"2026-12-10","registration_url":"https://example.com/reg","label_url":"https://example.com/label","price_url":"https://example.com/quote",
          "pack_unit":"L","pack_size":1,"rate_unit":"ml","rate":250,"rate_basis":"per_acre_per_application","pack_price_pkr":1200,
          "labour_pkr_per_acre":300,"labour_url":"https://example.com/labour","labour_date":"2026-12-10"}
        today=date(2026,12,20)
        q=c.estimate(VISION,"Multan",[r],today)["quotes"][0]
        self.assertEqual((q["material"],q["labour"],q["total"]),("300.00","300.00","600.00"))
        for change in [{"approved":False},{"price_date":"2025-12-10"},{"rate_unit":"g"},{"rate_basis":"per_litre"},{"rate":-5},{"price_url":""},{"locality":"Lahore"},{"growth_stages":["Tillering"]}]:
            self.assertEqual(c.estimate(VISION,"Multan",[r|change],today)["status"],"unavailable")
        self.assertIsNone(c.estimate(VISION,"Multan",[r|{"labour_pkr_per_acre":None}],today)["quotes"][0]["total"])
        self.assertEqual(c.estimate(VISION,"Multan",[],today)["status"],"unavailable")
        self.assertEqual(c.estimate(VISION|{"mode":"demo"},"Multan",[r],today)["status"],"demo")
