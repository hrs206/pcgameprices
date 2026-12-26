from django.shortcuts import render
import re
import math
from django.shortcuts import redirect
from django.core.exceptions import ValidationError
from .forms import SearchForm
from django.conf import settings
from django.contrib.gis.geoip2 import GeoIP2
from django.http import Http404

db = settings.db
listings = db["listings"]
trending_home = db["trending_home"]
below1000_home = db["below1000_home"]
above50_home = db["above50_home"]
genres = db["genres"]
socials = db["socials"]

vendors = {1: "Steam",
           2: "Green Man Gaming",
           3: "Gamersgate",
           4: "EA App",
           5: "Microsoft Store",
           6: "Epic games",
           7: "Dreamgame",
           8: "Indiegala",
           9: "2game",
           10: "Fanatical"}

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def get_user_location(request):
    ip = get_client_ip(request)
    g = GeoIP2()
    try:
        location = g.country_code(ip)
        return location
    except Exception as e:
        print(e)
        return None

def find_similar_documents(final_listings, target_doc_id, top_n=8):
    
    target_doc = final_listings.find_one({"pcgp_id": target_doc_id}, {"_id": 0, "pcgp_id": 1, "genre": 1})
    if not target_doc:
        return []

    target_genres = list(target_doc.get("genre", []))
    
    query = {"pcgp_id": {"$ne": target_doc_id}, "genre": {"$all": target_genres}}
    cursor = final_listings.find(query, {"_id": 0, "pcgp_id": 1, "genre": 1, "header_img_iu": 1, "title": 1})
    cursor = list(cursor)
    
    if len(cursor) >= 8:
        cursor = sorted(cursor, key=lambda x: x.get('weight', 0) + x.get('count', 0), reverse=True)
        top_similar_docs = cursor[:top_n]
    else:
        query = {"pcgp_id": {"$ne": target_doc_id}, "genre": {"$in": target_genres}}
        cursor = final_listings.find(query, {"_id": 0, "pcgp_id": 1, "genre": 1, "header_img_iu": 1, "title": 1})
    
        cursor = sorted(cursor, key=lambda x: x.get('weight', 0) + x.get('count', 0), reverse=True)
        top_similar_docs = cursor[:top_n]

    return top_similar_docs

def validate_price_filter(price_filter):
    valid_values = ['below_4000', 'below_2000', 'below_1000', 'below_500']
    if price_filter not in valid_values:
        raise ValidationError

def validate_discount_filter(discount_filter):
    valid_values = ['above_10', 'above_25', 'above_50', 'above_75']
    if discount_filter not in valid_values:
        raise ValidationError
    
def validate_genre_filter(genre_filter):
    genre_doc = genres.find_one(sort=[("datetime", -1)])
    valid_values = genre_doc["genre"]
    for genre in genre_filter:
        if genre not in valid_values:
            raise ValidationError

def get_sort_order(sort_option):
    if sort_option == "priceLowToHigh":
        return [("lowest.current_price", 1)] 
    elif sort_option == "priceHighToLow":
        return [("lowest.current_price", -1)]  
    elif sort_option == "discount":
        return [("lowest.discount", -1)]  
    else:
        return [("trending", -1)]  

def get_page(final_listings, query, sort_option, page_number, page_size=25, regex_patterns=None):
    offset = (page_number - 1) * page_size
    sort_order = get_sort_order(sort_option)
    if not query:
        query = {}

    pipeline = [
        {'$match': query},
        {'$addFields': {'trending': {'$add': ['$count', '$weight']}}},
        {'$sort': {sort_order[0][0]: sort_order[0][1], '_id': 1}},
        {'$project': {'_id': 0, "capsule_img_iu": 1, "title": 1, "lowest": 1, "pcgp_id": 1, "v_img": 1}},
        {'$skip': offset},
        {'$limit': page_size}     
    ]
    if regex_patterns and query:
        query["title_lower"] = {"$elemMatch": {"$all": regex_patterns}}            
        documents = final_listings.aggregate(pipeline)
    elif regex_patterns:
        documents = final_listings.find({"title_lower": {"$elemMatch": {"$all": regex_patterns}}}, {"_id": 0}).skip(offset).limit(page_size)
    elif query:
        documents = final_listings.aggregate(pipeline)
    else:
        documents = final_listings.aggregate(pipeline)
    return list(documents)

def home(request):
    currency = request.COOKIES.get('currency', None)
    if not currency:
        if "cc" in request.session:
            currency = request.session["cc"]
    if currency not in ("USD", "INR"):
        user_location = get_user_location(request)
        if user_location == "US":
            currency = "USD"
        elif user_location == "IN":
            currency = "INR"
        else:
            currency = "USD"
    request.session["cc"] = currency
    
    if currency == "USD":
        final_listings = db["final_listings_usd"]
        trending_home = db["trending_home_usd"]
        below1000_home = db["below1000_home_usd"]
        above50_home = db["above50_home_usd"]
    elif currency == "INR":
        final_listings = db["final_listings"]
        trending_home = db["trending_home"]
        below1000_home = db["below1000_home"]
        above50_home = db["above50_home"]
    
    trending_docs = list(trending_home.find({}, {"pcgp_id":1, "title": 1, "tr": 1, "trv_img": 1, "lowest": 1, "v_img": 1, "_id": 0}))
    below1000_docs = list(below1000_home.find({}, {"pcgp_id":1, "title": 1, "capsule_img_iu": 1, "lowest": 1, "v_img": 1, "_id": 0}))
    above50_docs = list(above50_home.find({}, {"pcgp_id":1, "title": 1, "capsule_img_iu": 1, "lowest": 1,  "v_img": 1,"_id": 0}))
    social_doc = socials.find_one(sort=[("datetime", -1)])
    form = SearchForm()

    context = {"tr": trending_docs, "b1000": below1000_docs, "a50": above50_docs, "form": form, "socials": social_doc, "currency": currency}
    return render(request, "index_1.html", context)

def content(request, id):
    try:
        listings.update_one({"pcgp_id": id}, {"$inc": {"count": 1}})
    except Exception as e:
        pass
    currency = request.COOKIES.get('currency', None)
    if not currency:
        if "cc" in request.session:
            currency = request.session["cc"]
    if currency not in ("USD", "INR"):
        user_location = get_user_location(request)
        if user_location == "US":
            currency = "USD"
        elif user_location == "IN":
            currency = "INR"
        else:
            currency = "USD"
    request.session["cc"] = currency

    if currency == "USD":
        final_listings = db["final_listings_usd"]
        trending_home = db["trending_home_usd"]
        below1000_home = db["below1000_home_usd"]
        above50_home = db["above50_home_usd"]
        try:
            listings.update_one({"pcgp_id": id}, {"$inc": {"usd_count": 1}})
        except Exception as e:
            pass
    elif currency == "INR":
        final_listings = db["final_listings"]
        trending_home = db["trending_home"]
        below1000_home = db["below1000_home"]
        above50_home = db["above50_home"]
        try:
            listings.update_one({"pcgp_id": id}, {"$inc": {"inr_count": 1}})
        except Exception as e:
            pass

    doc = final_listings.find_one({"pcgp_id": id}, { "title": 1, "description": 1, "genre": 1, "publisher": 1, "developer": 1, "min_req": 1, "rec_req": 1, "header_img_iu": 1, "price": 1, "release_date": 1, "external_links": 1, "_id": 0})
    if not doc:
        raise Http404()

    similar = find_similar_documents(final_listings, id)
    social_doc = socials.find_one(sort=[("datetime", -1)])
    form = SearchForm()

    context = {"doc": doc, "similar": similar, "form": form, "socials": social_doc, "currency": currency}
    return render(request, "content.html", context)

def deals(request):
    currency = request.COOKIES.get('currency', None)
    if not currency:
        if "cc" in request.session:
            currency = request.session["cc"]
    if currency not in ("USD", "INR"):
        user_location = get_user_location(request)
        if user_location == "US":
            currency = "USD"
        elif user_location == "IN":
            currency = "INR"
        else:
            currency = "USD"
    request.session["cc"] = currency

    if currency == "USD":
        final_listings = db["final_listings_usd"]
        trending_home = db["trending_home_usd"]
        below1000_home = db["below1000_home_usd"]
        above50_home = db["above50_home_usd"]
    elif currency == "INR":
        final_listings = db["final_listings"]
        trending_home = db["trending_home"]
        below1000_home = db["below1000_home"]
        above50_home = db["above50_home"]

    page_size = 25
    search_flag = False
    if request.method == 'GET':
        form = SearchForm(request.GET)
        if form.is_valid():
            search_term = form.cleaned_data.get('search_term')
            search_terms = search_term.lower().split(" ")
            regex_patterns = [re.compile(term) for term in search_terms]
            
            search_flag = True
    else:
        form = SearchForm()
        
    price_filter = request.GET.get('price')
    discount_filter = request.GET.get('discount')
    sort_filter = request.GET.get('sort')
    genre_filter = request.GET.get('genre')
    if genre_filter:
        genre_filter = genre_filter.split(",")

    try:
        if price_filter:
            validate_price_filter(price_filter)
        if discount_filter:
            validate_discount_filter(discount_filter)
        if genre_filter:
            validate_genre_filter(genre_filter)
    except ValidationError as e:
        return render(request, "deals.html")
    
    
    if price_filter and discount_filter and genre_filter:
        price_param = int(price_filter.split("_")[1])
        discount_param = int(discount_filter.split("_")[1])
        genre_param = genre_filter
        filter_query = {"lowest.current_price": {"$lt": price_param}, "lowest.discount": {"$gte": discount_param}, "genre": {"$all": genre_param}}
    elif price_filter and discount_filter:
        price_param = int(price_filter.split("_")[1])
        discount_param = int(discount_filter.split("_")[1])
        filter_query = {"lowest.current_price": {"$lt": price_param}, "lowest.discount": {"$gte": discount_param}}
    elif discount_filter and genre_filter:
        discount_param = int(discount_filter.split("_")[1])
        genre_param = genre_filter
        filter_query = {"lowest.discount": {"$gte": discount_param},  "genre": {"$all": genre_param}}
    elif price_filter and genre_filter:
        price_param = int(price_filter.split("_")[1])
        genre_param = genre_filter
        filter_query = {"lowest.current_price": {"$lt": price_param}, "genre": {"$all": genre_param}}
    elif price_filter:
        price_param = int(price_filter.split("_")[1])
        filter_query = {"lowest.current_price": {"$lt": price_param}}
    elif discount_filter:
        discount_param = int(discount_filter.split("_")[1])
        filter_query = {"lowest.discount": {"$gte": discount_param}}
    elif genre_filter:
        genre_param = genre_filter
        filter_query = {"genre": {"$all": genre_param}}
    else:
        filter_query = None

    if search_flag:
        if filter_query:
            query = filter_query
            query["title_lower"] = {"$elemMatch": {"$all": regex_patterns}}
            count = final_listings.count_documents(query)
        else:
            count = final_listings.count_documents({"title_lower": {"$elemMatch": {"$all": regex_patterns}}})
    else:
        if filter_query:
            query = filter_query
            count = final_listings.count_documents(query)
        else:
            count = final_listings.count_documents({})
  
    num_pages = math.ceil(count / page_size)
    vprev_page = 0
    vnext_page = 0
    next_page = 0
    prev_page = 0
    page_number = request.GET.get('page')

    if page_number:
        page_number = int(page_number)
        if page_number <= num_pages:
            if search_flag:
                docs = get_page(final_listings, filter_query, sort_filter, page_number=page_number, regex_patterns=regex_patterns)
            else:
                docs = get_page(final_listings, filter_query, sort_filter, page_number)
        else:
            if search_flag:
                docs = get_page(final_listings, filter_query, sort_filter, page_number=num_pages, regex_patterns=regex_patterns)
            else:
                docs = get_page(final_listings, filter_query, sort_filter, num_pages)
    else:
        page_number = 1
        if search_flag:
            docs = get_page(final_listings, filter_query, sort_filter, page_number, regex_patterns=regex_patterns)
        else:
            docs = get_page(final_listings, filter_query, sort_filter, page_number)

    if page_number:
        if page_number > 2:
            vprev_page= page_number-2
        
        if num_pages - page_number > 1:
            vnext_page = page_number+2 
        
        if num_pages - page_number > 0:
            next_page = page_number+1
        
        if page_number > 1:
            prev_page = page_number-1   

    social_doc = socials.find_one(sort=[("datetime", -1)])
    genre_doc = genres.find_one(sort=[("datetime", -1)]) 

    context = {"docs": docs, "socials": social_doc, "genres": genre_doc["genre"], "form": form, "sort": sort_filter, "last_page": num_pages, "vprev_page": vprev_page, "vnext_page": vnext_page, "next_page": next_page, "prev_page": prev_page, "number": page_number, "currency": currency}

    return render(request, "deals.html", context)

def custom_404(request, exception):
    return redirect('/')
