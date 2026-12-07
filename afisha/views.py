from urllib.parse import urlencode
from django.http import Http404, HttpResponseBadRequest, HttpResponsePermanentRedirect, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.views.generic import TemplateView
from .data import FILMS, GENRES, SESSIONS


def _get_film_or_404(film_id):
    for film in FILMS:
        if film["id"] == film_id:
            return film
    raise Http404("Film not found")


def _enrich_film(film):
    enriched = dict(film)
    enriched["genre_title"] = GENRES.get(film["genre"], film["genre"])
    return enriched


def home(request):
    context = {
        "genres": GENRES,
        "films_count": len(FILMS),
        "sessions_count": len(SESSIONS),
    }
    return render(request, "afisha/home.html", context)


def films_list(request):
    films = [_enrich_film(film) for film in FILMS]
    context = {
        "page_title": "Список фильмов",
        "heading": "Список фильмов",
        "films": films,
        "genres": GENRES,
        "active_genre": None,
        "is_paginated": False,
    }
    return render(request, "afisha/film_list.html", context)


def film_detail(request, film_id):
    film = _enrich_film(_get_film_or_404(film_id))
    sessions = [session for session in SESSIONS if session["film_id"] == film_id]
    context = {
        "film": film,
        "sessions": sessions,
        "genres": GENRES,
    }
    return render(request, "afisha/film_detail.html", context)


def film_sessions(request, film_id):
    film = _enrich_film(_get_film_or_404(film_id))
    sessions = [session for session in SESSIONS if session["film_id"] == film_id]
    context = {
        "film": film,
        "sessions": sessions,
        "genres": GENRES,
    }
    return render(request, "afisha/film_sessions.html", context)


def films_by_genre(request, genre, page=1):
    if genre not in GENRES:
        raise Http404("Genre not found")

    per_page = 2
    filtered = [_enrich_film(film) for film in FILMS if film["genre"] == genre]
    total_pages = max(1, (len(filtered) + per_page - 1) // per_page)

    if page < 1 or page > total_pages:
        raise Http404("Page not found")

    start = (page - 1) * per_page
    page_items = filtered[start : start + per_page]

    genre_title = GENRES[genre]
    context = {
        "page_title": f"Фильмы жанра: {genre_title} (стр. {page})",
        "heading": f"Фильмы жанра: {genre_title} (стр. {page} из {total_pages})",
        "films": page_items,
        "genres": GENRES,
        "active_genre": genre,
        "is_paginated": total_pages > 1,
        "page": page,
        "total_pages": total_pages,
        "has_prev": page > 1,
        "has_next": page < total_pages,
        "prev_page": page - 1,
        "next_page": page + 1,
    }
    return render(request, "afisha/film_list.html", context)


def search(request):
    query = request.GET.get("q", "").strip()
    selected_genres = request.GET.getlist("genre")
    max_price_raw = request.GET.get("max_price", "").strip()

    max_price = None
    if max_price_raw:
        if not max_price_raw.isdigit():
            return HttpResponseBadRequest("Error 400: max_price must be a positive integer.")
        max_price = int(max_price_raw)

    films_by_id = {f["id"]: _enrich_film(f) for f in FILMS}
    results = []

    for session in SESSIONS:
        film = films_by_id[session["film_id"]]
        if query and query.lower() not in film["title"].lower():
            continue
        if selected_genres and film["genre"] not in selected_genres:
            continue
        if max_price is not None and session["price"] > max_price:
            continue
        results.append({"film": film, "session": session})

    context = {
        "query": query,
        "selected_genres": selected_genres,
        "max_price_raw": max_price_raw,
        "results": results,
        "genres": GENRES,
    }
    return render(request, "afisha/search.html", context)


def book_ticket(request, session_id):
    session = next((s for s in SESSIONS if s["id"] == session_id), None)
    if not session:
        raise Http404("Session not found")

    film = _enrich_film(_get_film_or_404(session["film_id"]))

    if request.method == "POST":
        guest_name = request.POST.get("name", "").strip()
        if not guest_name:
            return HttpResponseBadRequest("Error 400: name is required.")
        query_string = urlencode({"name": guest_name, "session_id": session_id})
        redirect_url = f"{reverse('afisha:bookings')}?{query_string}"
        return HttpResponseRedirect(redirect_url)

    context = {
        "film": film,
        "session": session,
        "genres": GENRES,
    }
    return render(request, "afisha/booking.html", context)


def bookings(request):
    guest_name = request.GET.get("name", "").strip()
    session_id = request.GET.get("session_id", "").strip()
    if not guest_name or not session_id:
        return HttpResponseBadRequest("Missing guest name or session ID")

    context = {
        "guest_name": guest_name,
        "session_id": session_id,
        "genres": GENRES,
    }
    return render(request, "afisha/bookings.html", context)


class AboutView(TemplateView):
    template_name = "afisha/about.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["genres"] = GENRES
        context["cinema_name"] = "Cinema"
        context["address"] = "м. Харків, вул. Сумська, 10"
        context["halls_count"] = 3
        context["total_sessions"] = len(SESSIONS)
        return context


def cart_add(request, session_id):
    if request.method != "POST":
        return HttpResponseBadRequest("Only POST allowed")

    session = next((s for s in SESSIONS if s["id"] == session_id), None)
    if not session:
        raise Http404("Session not found")

    cart = request.session.get("cart", {})
    key = str(session_id)
    cart[key] = cart.get(key, 0) + 1
    request.session["cart"] = cart
    return HttpResponseRedirect(reverse("afisha:cart"))


def cart_clear(request):
    if request.method == "POST":
        request.session["cart"] = {}
    return HttpResponseRedirect(reverse("afisha:cart"))


def cart_view(request):
    cart = request.session.get("cart", {})
    sessions_by_id = {str(s["id"]): s for s in SESSIONS}
    films_by_id = {f["id"]: _enrich_film(f) for f in FILMS}

    cart_items = []
    total_sum = 0

    for session_id_str, qty in cart.items():
        session = sessions_by_id.get(session_id_str)
        if not session:
            continue
        film = films_by_id[session["film_id"]]
        subtotal = session["price"] * qty
        total_sum += subtotal
        cart_items.append(
            {
                "film": film,
                "session": session,
                "qty": qty,
                "subtotal": subtotal,
            }
        )

    context = {
        "cart_items": cart_items,
        "total_sum": total_sum,
        "genres": GENRES,
    }
    return render(request, "afisha/cart.html", context)


def old_movie_redirect(request, film_id):
    _get_film_or_404(film_id)
    return HttpResponsePermanentRedirect(reverse("afisha:film_detail", args=[film_id]))


def custom_404_view(request, exception):
    context = {
        "request_path": request.path,
        "genres": GENRES,
    }
    return render(request, "afisha/404.html", context, status=404)