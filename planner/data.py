"""STATIC, hand-built estimates in INR. Not live prices."""

# room = per double room per night, food = per person per day
DESTINATIONS = {
    "kerala": {"room": {"standard": 2000, "saver": 1100}, "food": {"standard": 550, "saver": 350},
               "auto": 800, "per_km": 18, "car_min": 2000, "pass": 0,
               "bases": ["Kochi", "Alleppey", "Munnar"], "active_bases": ["Kochi", "Munnar", "Alleppey"]},
    "goa": {"room": {"standard": 2500, "saver": 1300}, "food": {"standard": 700, "saver": 450},
            "auto": 900, "per_km": 18, "car_min": 2200, "pass": 0,
            "bases": ["Panaji", "Palolem"]},
    "rajasthan": {"room": {"standard": 2200, "saver": 1100}, "food": {"standard": 600, "saver": 400},
                  "auto": 800, "per_km": 16, "car_min": 2500, "pass": 0,
                  "bases": ["Jaipur", "Jodhpur", "Udaipur"]},
    "switzerland": {"room": {"standard": 16000, "saver": 9000}, "food": {"standard": 6000, "saver": 3500},
                    "auto": 0, "per_km": 0, "car_min": 0, "pass": 4500,  # transit, per person per day
                    "bases": ["Zurich", "Lucerne", "Interlaken"]},
}

COORDS = {
    "Kochi": (9.9312, 76.2673), "Alleppey": (9.4981, 76.3388), "Munnar": (10.0889, 77.0595),
    "Panaji": (15.4909, 73.8278), "Palolem": (15.0100, 74.0232),
    "Jaipur": (26.9124, 75.7873), "Jodhpur": (26.2389, 73.0243), "Udaipur": (24.5854, 73.7125),
    "Zurich": (47.3769, 8.5417), "Lucerne": (47.0502, 8.3093), "Interlaken": (46.6863, 7.8632),
}

def _a(name, fee, hours, easy=True, indoor=False):
    return {"name": name, "fee": fee, "hours": hours, "easy": easy, "indoor": indoor}

PLACES = {
    "Kochi": [_a("Fort Kochi and Chinese fishing nets", 0, 2), _a("Mattancherry Palace", 10, 1.5, indoor=True),
              _a("Kathakali show", 400, 2, indoor=True), _a("Kerala Folklore Museum", 200, 2, indoor=True),
              _a("Marine Drive evening walk", 0, 1)],
    "Alleppey": [_a("Shared backwater boat ride", 600, 3), _a("Alappuzha beach sunset", 0, 1.5),
                 _a("Coir museum", 50, 1, indoor=True), _a("Village canoe tour", 500, 3)],
    "Munnar": [_a("Tea Museum", 125, 1.5, indoor=True), _a("Mattupetty Dam", 50, 2),
               _a("Tea garden viewpoint", 0, 2), _a("Meesapulimala trek", 2000, 8, easy=False)],
    "Panaji": [_a("Fontainhas walk", 0, 2), _a("Old Goa churches", 0, 3), _a("Goa State Museum", 20, 1.5, indoor=True),
               _a("Mandovi river cruise", 500, 1.5)],
    "Palolem": [_a("Palolem beach", 0, 3), _a("Cabo de Rama fort", 0, 2), _a("Dolphin boat trip", 400, 2)],
    "Jaipur": [_a("Amber Fort", 200, 3), _a("City Palace", 300, 2, indoor=True), _a("Albert Hall Museum", 100, 1.5, indoor=True),
               _a("Hawa Mahal", 50, 1)],
    "Jodhpur": [_a("Mehrangarh Fort", 200, 3), _a("Clock tower market", 0, 2), _a("Jaswant Thada", 50, 1)],
    "Udaipur": [_a("City Palace Udaipur", 400, 3, indoor=True), _a("Lake Pichola boat ride", 500, 1), _a("Saheliyon ki Bari", 50, 1)],
    "Zurich": [_a("Old Town walk", 0, 2), _a("Swiss National Museum", 1300, 2, indoor=True)],
    "Lucerne": [_a("Chapel Bridge", 0, 1), _a("Transport Museum", 3200, 3, indoor=True)],
    "Interlaken": [_a("Harder Kulm", 4000, 3), _a("Lakeside walk", 0, 2)],
}

DESTINATIONS["varanasi"] = {"room": {"standard": 1800, "saver": 1000}, "food": {"standard": 500, "saver": 300},
                            "auto": 700, "per_km": 16, "car_min": 2000, "pass": 0, "bases": ["Varanasi"]}
COORDS["Varanasi"] = (25.3176, 82.9739)
PLACES["Varanasi"] = [_a("Dashashwamedh Ghat evening aarti", 0, 2), _a("Kashi Vishwanath Temple", 0, 2.5),
                      _a("Morning boat ride on the Ganga", 300, 1.5), _a("Sarnath and its museum", 50, 3),
                      _a("Ramnagar Fort", 100, 2), _a("Bharat Kala Bhavan museum", 50, 1.5, indoor=True),
                      _a("Assi Ghat walk", 0, 1.5)]

# Hand-built so these cities work even when the live places servers fail
for _city, _coords, _sights in [
    ("Chennai", (13.0827, 80.2707), [
        _a("Kapaleeshwarar Temple", 0, 2), _a("Marina Beach", 0, 2), _a("Parthasarathy Temple", 0, 1.5),
        _a("Elliot's Beach", 0, 2), _a("Government Museum", 50, 2.5, indoor=True),
        _a("Fort St. George Museum", 50, 2, indoor=True), _a("Santhome Basilica", 0, 1)]),
    ("Warangal", (17.9689, 79.5941), [
        _a("Thousand Pillar Temple", 0, 1.5), _a("Bhadrakali Temple", 0, 1.5), _a("Warangal Fort", 25, 2.5),
        _a("Bhadrakali Lake walk", 0, 1)]),
]:
    DESTINATIONS[_city.lower()] = {"room": {"standard": 2000, "saver": 1100}, "food": {"standard": 600, "saver": 350},
                                   "auto": 800, "per_km": 18, "car_min": 2000, "pass": 0, "bases": [_city]}
    COORDS[_city], PLACES[_city] = _coords, _sights
