"""Explicit private quote service identity; research does not adopt a price."""
from copy import deepcopy
from decimal import Decimal
import unittest

from quote_research_model import (new_quote, validate_quote, empty_collection,
    upsert_quote, encode_collection, decode_collection, quote_difference,
    comparable_quotes, normalize_input_amount)
from trip_plan_model import new_plan


class Fin12BoundQuoteTests(unittest.TestCase):
    def setUp(self):
        self.plan = new_plan()
        self.ticket_binding = {"destination_id": "basel", "attraction_id": "basel_munster",
                               "documented_free": False, "conditions": "Adult admission"}
        self.rail_binding = {"origin_id": "colmar", "destination_id": "basel",
                             "direction": "outbound", "fare_class": "second",
                             "conditions": "Adult ordinary fare, no discount"}

    def quote(self, **changes):
        fields = dict(plan_id=self.plan["plan_id"], name="Example ticket", category="ticket",
                      amount="12.50", currency="CHF", unit="person", city_id="basel",
                      quantity=2, travelers=2, start_date="2027-10-09", end_date="2027-10-09",
                      source_url="https://example.org/ticket", researched_at="2026-11-16",
                      binding=deepcopy(self.ticket_binding))
        fields.update(changes)
        return new_quote(**fields)

    def test_ticket_scope_and_quantity(self):
        a = self.quote()
        b = self.quote(amount="14")
        self.assertEqual(quote_difference(a, b), Decimal("3.00"))
        self.assertFalse(comparable_quotes(a, self.quote(binding={
            **self.ticket_binding, "attraction_id": "another_attraction"})))
        self.assertFalse(comparable_quotes(a, self.quote(binding={
            **self.ticket_binding, "conditions": "Student only"})))
        self.assertFalse(comparable_quotes(a, self.quote(start_date="2027-10-10",
                                                          end_date="2027-10-10")))
        legacy = self.quote(binding=None, end_date="2027-10-10")
        self.assertIsNone(quote_difference(a, legacy))
        coll = upsert_quote(upsert_quote(empty_collection(), legacy), a)
        self.assertEqual(decode_collection(encode_collection(coll)), coll)

    def test_zero_requires_explicit_ticket_gratuity(self):
        with self.assertRaises(ValueError):
            self.quote(amount="0")
        free = self.quote(amount="0", binding={**self.ticket_binding,
                                                "documented_free": True})
        self.assertEqual(validate_quote(free), free)
        self.assertEqual(normalize_input_amount("0,00", allow_zero=True), "0.00")
        with self.assertRaises(ValueError):
            normalize_input_amount("0")
        with self.assertRaises(ValueError):
            self.quote(binding={**self.ticket_binding, "documented_free": True})
        with self.assertRaises(ValueError):
            self.quote(amount="0", source_url=None,
                       binding={**self.ticket_binding, "documented_free": True})

    def test_direction_class_and_unit(self):
        a = self.quote(category="intercity_train", unit="person_oneway",
                       binding=self.rail_binding)
        b = self.quote(category="intercity_train", unit="person_oneway",
                       binding={**self.rail_binding, "origin_id": "basel",
                                "destination_id": "colmar", "direction": "inbound"})
        self.assertIsNone(quote_difference(a, b))
        for change in ({"unit": "person_roundtrip"}, {"quantity": 1},
                       {"amount": "0"}, {"end_date": "2027-10-10"},
                       {"binding": {**self.rail_binding, "fare_class": "unknown"}}):
            args = {"category": "intercity_train", "unit": "person_oneway",
                    "binding": self.rail_binding, **change}
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.quote(**args)

    def test_no_global_relaxation_or_implicit_binding(self):
        for change in ({"category": "housing"}, {"source_url": None},
                       {"quantity": 3}, {"travelers": 1}, {"city_id": "colmar"},
                       {"start_date": None, "end_date": None}, {"binding": None}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.quote(**change)

    def test_material_revision_never_reuses_an_edited_or_deleted_quote(self):
        quote = self.quote()
        collection = upsert_quote(empty_collection(), quote)
        original = collection["quotes"][0]
        token = original["binding_revision"]
        collection = upsert_quote(collection, {**original, "favorite": True,
                                                 "name": "Renamed"})
        self.assertEqual(collection["quotes"][0]["binding_revision"], token)
        collection = upsert_quote(collection, {**original, "amount": "12.500"})
        self.assertEqual(collection["quotes"][0]["binding_revision"], token)
        collection = upsert_quote(collection, {**original, "amount": "20"})
        changed = collection["quotes"][0]["binding_revision"]
        self.assertNotEqual(changed, token)
        collection = upsert_quote(collection, original)
        restored = collection["quotes"][0]["binding_revision"]
        self.assertNotIn(restored, (token, changed))
        from quote_research_model import remove_quote
        collection = upsert_quote(remove_quote(collection, original["id"]), original)
        self.assertNotIn(collection["quotes"][0]["binding_revision"],
                         (token, changed, restored))

    def test_occurrence_admission_requires_selection_date_and_current_revision(self):
        from attractions_model import load_attractions
        from tests.test_fin08_reserve_replay import fixture
        from quote_research_model import bound_occurrence, reviewed_bound_quote, remove_quote
        catalog = load_attractions()
        plan = fixture()
        plan["assignments"] = {"2027-10-09": "basel"}
        quote = self.quote(plan_id=plan["plan_id"], category="intercity_train",
                           unit="person_oneway", binding={**self.rail_binding,
                           "origin_id": plan["base_city"]})
        collection = upsert_quote(empty_collection(), quote)
        saved = collection["quotes"][0]
        q, occurrence = reviewed_bound_quote(collection, plan, catalog, saved["id"],
                                             saved["binding_revision"])
        self.assertEqual(q, saved)
        self.assertEqual(occurrence["slot"], ("rail", "basel", "outbound"))
        self.assertEqual(bound_occurrence(q, plan, catalog), occurrence)
        for candidate in ({**plan, "assignments": {}},
                          {**plan, "assignments": {"2027-10-10": "basel"}},
                          {**plan, "assignments": {"2027-10-09": "basel",
                                                   "2027-10-10": "basel"}},
                          {**plan, "base_city": "strasbourg"}):
            with self.assertRaises(ValueError):
                bound_occurrence(q, candidate, catalog)
        with self.assertRaises(ValueError):
            reviewed_bound_quote(None, plan, catalog, saved["id"], saved["binding_revision"])
        changed = upsert_quote(collection, {**saved, "amount": "30"})
        for candidate in (changed, remove_quote(collection, saved["id"])):
            with self.assertRaises(ValueError):
                reviewed_bound_quote(candidate, plan, catalog, saved["id"],
                                     saved["binding_revision"])

    def test_canonical_projection_replaces_only_selected_ticket_and_direction(self):
        from data_model import load_data
        from tests.test_fin08_reserve_replay import fixture
        from route_budget_model import grounded_itinerary_projection
        plan=fixture()
        plan["assignments"]={"2027-10-09":"basel"}
        ticket=self.quote(plan_id=plan["plan_id"])
        rail=self.quote(plan_id=plan["plan_id"],category="intercity_train",
                        unit="person_oneway",amount="31.25",
                        binding={**self.rail_binding,"origin_id":plan["base_city"]})
        collection=upsert_quote(upsert_quote(empty_collection(),ticket),rail)
        choices=[(q["id"],q["binding_revision"]) for q in collection["quotes"]]
        before=deepcopy((plan,collection))
        data=load_data()
        automatic=grounded_itinerary_projection(data,False,plan)
        reviewed=grounded_itinerary_projection(data,False,plan,
            private_quote_collection=collection,private_quote_choices=choices)
        rows=reviewed["destination_details"]["basel"]["breakdown"]
        admissions=[r for r in rows if r.get("attraction_id")=="basel_munster"
                    and r.get("kind")=="admission"]
        outbound=[r for r in rows if r.get("direction")=="outbound"
                  and r.get("kind")=="rail_direction"]
        self.assertEqual(len(admissions),1)
        self.assertEqual(len(outbound),1)
        self.assertEqual(admissions[0]["known_eur"],25)
        self.assertEqual(outbound[0]["known_eur"],62.5)
        self.assertEqual(admissions[0]["decision_origin"],"adopted")
        self.assertEqual(outbound[0]["currency"],"CHF")
        original=automatic["destination_details"]["basel"]["breakdown"]
        def unaffected(items):
            return [r for r in items if r.get("attraction_id")!="basel_munster"
                    and r.get("direction")!="outbound"]
        # Cent allocation can shift due to currency rounding; native amounts
        # and occurrence identity must not change for independent expenses.
        def native(items):
            return [(r["item"],r["currency"],r["known_eur"]) for r in unaffected(items)]
        self.assertEqual(native(rows),native(original))
        self.assertEqual((plan,collection),before)
        with self.assertRaises(ValueError):
            grounded_itinerary_projection(data,False,plan,
                private_quote_collection=collection,private_quote_choices=choices+choices)

    def test_private_adoption_archive_and_revision_revocation(self):
        from attractions_model import load_attractions
        from tests.test_fin08_reserve_replay import fixture
        from financial_adoption_model import (adopt_private_quote, decisions,
            reconcile_fare_adoptions, resolve_private_quote_adoptions,
            invalidate_private_quote_revisions)
        from financial_adoption_archive import archive_records, restore_financial_records
        plan=fixture()
        plan["assignments"]={"2027-10-09":"basel"}
        catalog=load_attractions()
        collection=upsert_quote(empty_collection(),self.quote(plan_id=plan["plan_id"]))
        q=collection["quotes"][0]
        state={"rec03a_identity":"synthetic-owner"}
        with self.assertRaises(ValueError):
            adopt_private_quote(state,plan,catalog,collection,q["id"],q["binding_revision"])
        self.assertEqual(decisions(state,plan),{})
        adopt_private_quote(state,plan,catalog,collection,q["id"],q["binding_revision"],
                            confirmed=True)
        records=decisions(state,plan)
        pointer=records["private_quotes"][0]
        self.assertEqual(set(pointer),{"quote_id","binding_revision","scope"})
        archived=archive_records(records,plan)
        restored=restore_financial_records(archived,plan)
        self.assertEqual(restored,records)
        active,status=resolve_private_quote_adoptions(plan,restored,collection,catalog)
        self.assertEqual(active,[(q["id"],q["binding_revision"])])
        self.assertEqual(status[q["id"]]["state"],"adopted")
        self.assertFalse(resolve_private_quote_adoptions(plan,restored,None,catalog)[0])
        changed=upsert_quote(collection,{**q,"amount":"16"})
        self.assertFalse(resolve_private_quote_adoptions(plan,restored,changed,catalog)[0])
        revoked=invalidate_private_quote_revisions(restored,changed)
        self.assertTrue(revoked["private_quotes"][0]["invalidated"])
        self.assertFalse(resolve_private_quote_adoptions(plan,revoked,collection,catalog)[0])
        old_backup=restore_financial_records(archived,plan,local_backup=True)
        self.assertFalse(resolve_private_quote_adoptions(plan,old_backup,collection,catalog)[0])
        removed={**plan,"assignments":{}}
        revoked=reconcile_fare_adoptions(plan,removed,records,catalog=catalog)
        readded=reconcile_fare_adoptions(removed,plan,revoked,catalog=catalog)
        self.assertFalse(resolve_private_quote_adoptions(plan,readded,collection,catalog)[0])
        editorial={**plan,"revision":plan["revision"]+1}
        self.assertEqual(reconcile_fare_adoptions(plan,editorial,records,catalog=catalog),records)
        state["rec03a_identity"]="different-owner"
        self.assertEqual(decisions(state,plan),{})
        self.assertNotIn("invalidated",pointer)

    def test_persisted_pointer_fails_closed_in_canonical_projection(self):
        from attractions_model import load_attractions
        from data_model import load_data
        from tests.test_fin08_reserve_replay import fixture
        from financial_adoption_model import adopt_private_quote, decisions
        from route_budget_model import grounded_itinerary_projection
        plan=fixture()
        plan["assignments"]={"2027-10-09":"basel"}
        collection=upsert_quote(empty_collection(),self.quote(plan_id=plan["plan_id"]))
        q=collection["quotes"][0]
        state={"rec03a_identity":"synthetic-owner"}
        adopt_private_quote(state,plan,load_attractions(),collection,q["id"],
                            q["binding_revision"],confirmed=True)
        records=decisions(state,plan)
        data=load_data()
        automatic=grounded_itinerary_projection(data,False,plan)
        missing=grounded_itinerary_projection(data,False,plan,adoptions=records)
        self.assertEqual(missing["partial_total_brl"],automatic["partial_total_brl"])
        self.assertEqual(missing["private_quote_status"][q["id"]]["state"],"review")
        active=grounded_itinerary_projection(data,False,plan,adoptions=records,
                                             private_quote_collection=collection)
        self.assertEqual(active["private_quote_status"][q["id"]]["state"],"adopted")
        self.assertEqual(len([r for r in active["destination_details"]["basel"]["breakdown"]
            if r.get("attraction_id")=="basel_munster" and r.get("decision_origin")=="adopted"]),1)
