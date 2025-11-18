import json
import hrequests
from bs4 import BeautifulSoup
import os
from json_repair import repair_json
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from ..database import SessionLocal, get_session
from ..models import ListProperty, Province, PropertyScrape
from contextlib import contextmanager
import logging
import requests
import time
import concurrent.futures

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def ensure_directory_exists(directory):
    if not os.path.exists(directory):
        os.makedirs(directory)


def get_listing_base_url(province_name: str, search_after: int):
    headers = {
        "Host": "search.asia.lamudi.sector.run",
        "Accept": "*/*",
        "Content-Type": "application/json",
        "Authorization": "Basic bGFtdWRpLWlkLXByb2R1Y3Rpb24tc2VhcmNoOjZVejNySSY9VmZoSVkqdGdRS1FpKGEmKm19MnRHQXRs",
        "User-Agent": "Lamudi/1 CFNetwork/1494.0.7 Darwin/23.4.0",
        "Accept-Language": "en-US,en;q=0.9",
    }

    # komersial,apartemen,rumah,tanah
    body = {
        "size": 5000,
        ""
        "query": {
            "function_score": {
                "boost_mode": "replace",
                "query": {
                    "bool": {
                        "must": [
                            {"term": {"purpose": "for-sale"}},
                            {"term": {"category.slug": "apartemen"}},
                            {"terms": {"location.slug": ["/" + province_name]}},
                        ]
                    }
                },
                "functions": [
                    {
                        "script_score": {
                            "script": (
                                "double cvrPdpSku = doc.containsKey('scoreDetails.cvrPdpSku') && doc['scoreDetails.cvrPdpSku'].size() > 0 ? doc['scoreDetails.cvrPdpSku'].value : 0; "
                                "double ctrClpSku = doc.containsKey('scoreDetails.ctrClpSku') && doc['scoreDetails.ctrClpSku'].size() > 0 ? doc['scoreDetails.ctrClpSku'].value : 0; "
                                "double leadScoreSku = doc.containsKey('scoreDetails.leadScoreSku') && doc['scoreDetails.leadScoreSku'].size() > 0 ? doc['scoreDetails.leadScoreSku'].value : 0; "
                                "double viewScoreSku = doc.containsKey('scoreDetails.viewScoreSku') && doc['scoreDetails.viewScoreSku'].size() > 0 ? doc['scoreDetails.viewScoreSku'].value : 0; "
                                "double cplScoreSku = doc.containsKey('scoreDetails.cplScoreSku') && doc['scoreDetails.cplScoreSku'].size() > 0 ? doc['scoreDetails.cplScoreSku'].value : 0; "
                                "double premiumScore = doc.containsKey('scoreDetails.premiumScore') && doc['scoreDetails.premiumScore'].size() > 0 ? doc['scoreDetails.premiumScore'].value : 0; "
                                "return (cvrPdpSku * 300 + ctrClpSku * 300 + leadScoreSku * 3 + viewScoreSku * 7 + cplScoreSku * 150 + premiumScore * 500) / 6"
                            )
                        }
                    }
                ],
                "score_mode": "avg",
            }
        },
        "track_total_hits": 1000000,
        "sort": [{"id": "asc"}],
    }
    if search_after != 0:
        body["search_after"] = [str(search_after)]
        print("Search after:", search_after)

    # Encode the data
    data = (
        json.dumps({"index": "lamudi-id-production-ads-id"})
        + "\n"
        + json.dumps(body)
        + "\n"
    )

    response = hrequests.post(
        "https://search.asia.lamudi.sector.run/_msearch",
        headers=headers,
        data=data,
        verify=False,
    )

    data = json.loads(response.text)
    print(len(data["responses"][0]["hits"]["hits"]))
    return data


def get_listingv2(start_from_province: int):
    with get_session() as session:
        province_list = (
            session.query(Province).filter(Province.id >= start_from_province).all()
        )
        for province in province_list:
            data = get_listing_base_url(str(province.name), 0)
            total_data = data["responses"][0]["hits"]["total"]["value"]
            print(f"{province.name} - {total_data}")
            last_id = 0
            hits = len(data["responses"][0]["hits"]["hits"])
            properties_to_insert = []

            # Collect initial properties
            for item in data["responses"][0]["hits"]["hits"]:
                property_url = (
                    "https://www.lamudi.co.id/" + item["_source"]["slug_l1"] + ".html"
                )

                # Find category slug where level is 0
                category = None
                for cat in item["_source"]["category"]:
                    if cat["level"] == 0:
                        category = cat["slug"]
                        break

                list_property = ListProperty(
                    url=property_url,
                    province_id=province.id,
                    external_id=item["_source"]["externalID"],
                    category=category,
                    already_scraped=0,
                )
                properties_to_insert.append(list_property)

            while hits < total_data:
                last_id = data["responses"][0]["hits"]["hits"][-1]["_source"]["id"]
                data = get_listing_base_url(str(province.name), last_id)
                hits += len(data["responses"][0]["hits"]["hits"])

                # Collect more properties
                for item in data["responses"][0]["hits"]["hits"]:
                    property_url = (
                        "https://www.lamudi.co.id/"
                        + item["_source"]["slug_l1"]
                        + ".html"
                    )

                    # Find category slug where level is 0
                    category = None
                    for cat in item["_source"]["category"]:
                        if cat["level"] == 0:
                            category = cat["slug"]
                            break

                    list_property = ListProperty(
                        url=property_url,
                        province_id=province.id,
                        external_id=item["_source"]["externalID"],
                        category=category,
                        already_scraped=0,
                    )
                    properties_to_insert.append(list_property)

                print(f"{province.name} - {hits}/{total_data}")

            # Remove duplicates based on URL
            existing_urls = set(
                url
                for (url,) in session.query(ListProperty.url)
                .filter(
                    ListProperty.url.in_([prop.url for prop in properties_to_insert])
                )
                .all()
            )
            unique_properties = [
                prop for prop in properties_to_insert if prop.url not in existing_urls
            ]

            # Bulk save all unique properties
            try:
                session.bulk_save_objects(unique_properties)
                session.commit()
            except IntegrityError as e:
                session.rollback()
                logger.error(f"Error inserting data: {e}")


def get_listings():
    with get_session() as session:
        # Ambil semua provinsi dari tabel `province`
        provinsi_list = session.query(Province).all()

        for prov in provinsi_list:
            current_page = 1
            end_page = None

            initial_url = (
                f"https://www.lamudi.co.id/jual/{prov.name.replace(' ', '-')}/"
            )
            response = hrequests.get(initial_url)
            soup = BeautifulSoup(response.text, "html.parser")
            pagination_div = soup.find("div", class_="BaseSection Pagination")

            if pagination_div:
                pagination_end = pagination_div.get("data-pagination-end")  # type: ignore #
                end_page = int(pagination_end)  # type: ignore
            else:
                end_page = 1

            for current_page in range(1, end_page + 1):
                if current_page == 1:
                    url = (
                        f"https://www.lamudi.co.id/jual/{prov.name.replace(' ', '-')}/"
                    )
                else:
                    url = f"https://www.lamudi.co.id/jual/{prov.name.replace(' ', '-')}/?page={current_page}"

                response = hrequests.get(url)
                soup = BeautifulSoup(response.text, "html.parser")
                scripts = soup.find_all("script", type="application/ld+json")
                for script in scripts:
                    json_content = script.string.strip()
                    if "RealEstateListing" in json_content:
                        json_content = json.loads(json_content)
                        main_entity = json_content.get("mainEntity", {})
                        item_list = main_entity.get("itemListElement", [])

                        with get_session() as session:
                            for item in item_list:
                                property_url = item.get("item", {}).get("url", "")
                                if property_url:
                                    # Check if the property URL already exists in the database
                                    existing_property = (
                                        session.query(ListProperty)
                                        .filter_by(url=property_url)
                                        .first()
                                    )
                                    if not existing_property:
                                        list_property = ListProperty(
                                            url=property_url,
                                            province_id=prov.id,
                                            already_scraped=0,
                                        )
                                        session.add(list_property)
                            try:
                                session.commit()
                            except IntegrityError as e:
                                session.rollback()
                                logger.error(f"Error inserting data: {e}")

                print(f"{prov.name} - Page {current_page}/{end_page}")


def get_detail(url):
    headers = {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Sec-Fetch-Site": "same-origin",
        "Sec-Fetch-Dest": "document",
        "Accept-Language": "en-GB,en-US;q=0.9,en;q=0.8",
        "Sec-Fetch-Mode": "navigate",
        "Host": "www.lamudi.co.id",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
        "Referer": "https://www.lamudi.co.id/jual/jakarta/",
        "Connection": "keep-alive",
    }

    response = hrequests.get(
        url,
        headers=headers,
    )
    soup = BeautifulSoup(response.text, "html.parser")
    script_tag = None
    for script in soup.find_all("script"):
        if "dataLayer" in script.string if script.string else "":
            script_tag = script
            break

    if script_tag:

        data_string = script_tag.string
        if "dataLayer =" in data_string:
            start_index = data_string.index("{")
            end_index = data_string.rindex("];")
            data_json = data_string[start_index:end_index]

            # print("Data JSON yang akan di-decode:", data_json)

            data = json.dumps(data_json)
            data = json.loads(data)
            json_fix = repair_json(data, return_objects=True)
            # save to file
            return json_fix

    else:
        print("Tidak ditemukan tag <script> yang mengandung 'dataLayer'.")


def get_detailv2(external_id):
    headers = {
        "Host": "api-id.lamudi.co.id",
        "Accept": "*/*",
        "X-Requested-With": "XMLHttpRequest",
        "User-Agent": "Lamudi/4.10.3 (com.lamudi.gamoraid; build:1; iOS 17.4.1) Alamofire/5.8.0",
        "Accept-Language": "en",
        "Cache-Control": "no-cache",
    }

    response = hrequests.get(
        "https://api-id.lamudi.co.id/api/listing/" + external_id,
        headers=headers,
        verify=False,
    )
    data = response.text
    # save to file
    with open("coba.json", "w") as f:
        f.write(data)
    return data


def get_kodepos(longitude: float, latitude: float):
    response = requests.get(
        f"http://100.120.202.82:3000/detect/?latitude={latitude}&longitude={longitude}"
    )
    data = response.json()
    kodepos = data["data"]["code"]
    return kodepos

def find_all_with_prefix(obj, prefix):
    result = []

    def search(item):
        if isinstance(item, str) and item.startswith(prefix):
            result.append(item)
        elif isinstance(item, dict):
            for value in item.values():
                search(value)
        elif isinstance(item, list):
            for element in item:
                search(element)     

    search(obj)
    return result


import concurrent.futures
import json
import time
from sqlalchemy.exc import IntegrityError

def process_property(item, category):
    data = get_detailv2(item.external_id)
    data2 = get_detail(item.url)
    with get_session() as session:
        try:
            if data2[0]["search_type"] == "search_catalog":   # type: ignore
                print("Skip")
                # already scraped to 3
                session.execute(
                    ListProperty.__table__.update()
                    .where(ListProperty.external_id == item.external_id)
                    .values(already_scraped=3)
                )
                session.commit()
                return
        except KeyError:
            pass

    data = json.loads(data)
    scraper_date = time.strftime("%Y-%m-%d")
    scraper_source = "lamudi"
    property_id = int(data["id"])
    property_name = data["title"]
    property_url = "https://www.lamudi.co.id/" + data["slug"] + ".html"
    property_image = data.get("coverPhoto", {}).get("url", None)
    developer_name = data["contactName"]  # type: ignore
    property_type = None
    building_type = "apartemen" if item.category == "apartemen" else "house"
    is_property_available = None
    is_under_construction = None
    property_description = data["description"]
    property_province = None
    property_city = None
    property_district = None
    for loc in data["location"]:
        if loc["level"] == 1:
            property_province = loc["name_l1"]
        elif loc["level"] == 2:
            property_city = loc["name_l1"]
        elif loc["level"] == 3:
            property_district = loc["name_l1"]

    property_street = None
    property_postal_code = get_kodepos(data["geography"]["lng"], data["geography"]["lat"])
    latitude = data["geography"]["lat"]
    longitude = data["geography"]["lng"]
    surface_area_min = None
    surface_area_max = None
    for amenity in data["amenities"][0]["amenities"]:
        if amenity["slug"] == "land_size":
            surface_area_max = float(amenity["value"])
            break

    building_area_min = None
    building_area_max = None
    if item.category == "rumah":
        for amenity in data["amenities"][0]["amenities"]:
            if amenity["slug"] == "building_size":
                building_area_max = float(amenity["value"])
                break

    number_of_floor_min = None
    number_of_floor_max = None
    bedroom_count_min = None
    bedroom_count_max = None
    for amenity in data["amenities"][0]["amenities"]:
        if amenity["slug"] == "bedrooms":
            bedroom_count_max = int(amenity["value"])
            break

    restroom_count_min = None
    restroom_count_max = None
    currency_price = "IDR"
    min_unit_price = None
    max_unit_price = data["price"]
    remaining_unit = None
    certificate_type = None
    installment = None
    try:
        phone_number = find_all_with_prefix(data["phoneNumber"], "+62")[0]
    except IndexError:
        print("No phone number")
        phone_number = None

    property = {
        "scraper_source": scraper_source,
        "property_id": str(property_id),
        "property_name": property_name,
        "property_url": property_url,
        "property_image": property_image,
        "developer_name": developer_name,
        "property_type": property_type,
        "building_type": building_type,
        "is_property_available": is_property_available,
        "is_under_construction": is_under_construction,
        "property_description": property_description,
        "property_province": property_province,
        "property_city": property_city,
        "property_district": property_district,
        "property_street": property_street,
        "property_postal_code": str(property_postal_code),
        "latitude": latitude,
        "longitude": longitude,
        "surface_area_min": surface_area_min,
        "surface_area_max": surface_area_max,
        "building_area_min": building_area_min,
        "building_area_max": building_area_max,
        "number_of_floor_min": number_of_floor_min,
        "number_of_floor_max": number_of_floor_max,
        "bedroom_count_min": bedroom_count_min,
        "bedroom_count_max": bedroom_count_max,
        "restroom_count_min": restroom_count_min,
        "restroom_count_max": restroom_count_max,
        "currency_price": currency_price,
        "min_unit_price": min_unit_price,
        "max_unit_price": float(max_unit_price),
        "remaining_unit": remaining_unit,
        "certificate_type": certificate_type,
        "installment": installment,
        "phone_number": phone_number,
        "external_id": item.external_id,
    }
    print(item.external_id, category)
    with get_session() as session:
        try:
            session.execute(
                ListProperty.__table__.update()
                .where(ListProperty.external_id == item.external_id)
                .values(already_scraped=1)
            )
            session.commit()
        except IntegrityError as e:
            session.rollback()
            logger.error(f"Error updating data: {e}")
        try:
            session.execute(
                PropertyScrape.__table__.insert().values(property)
            )
            session.commit()
        except IntegrityError as e:
            session.rollback()
            logger.error(f"Error inserting data: {e}")

def get_detail_main(category: str):
    with get_session() as session:
        properties = (
            session.query(ListProperty)
            .filter_by(category=category, already_scraped=0)
            .all()
        )

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        futures = [executor.submit(process_property, item, category) for item in properties]
        for future in concurrent.futures.as_completed(futures):
            try:
                future.result()
            except Exception as e:
                logger.error(f"Error processing property: {e}")


# get_listingv2(0)
# get_detailv2("84941285")
# get_detail("https://www.lamudi.co.id/dijual-ruko-1-lantai-3-pintu-berikut-tanah-kapling-168265196946.html")

# get_listing_base_url("jakarta", 0)
get_detail_main("rumah")
