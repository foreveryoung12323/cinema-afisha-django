from django.urls import include, path
from django.views.generic import TemplateView
from . import views

app_name = "afisha"

film_patterns = [
    path("sessions/", views.film_sessions, name="film_sessions"),
]

urlpatterns = [
    path("", views.home, name="home"),
    path("films/", views.films_list, name="films_list"),
    path("films/<int:film_id>/", views.film_detail, name="film_detail"),
    path("films/<int:film_id>/", include(film_patterns)),
    path("films/genre/<slug:genre>/", views.films_by_genre, name="films_by_genre"),
    path("films/genre/<slug:genre>/page/<int:page>/", views.films_by_genre, name="films_by_genre_page"),
    path("search/", views.search, name="search"),
    path("book/<int:session_id>/", views.book_ticket, name="book_ticket"),
    path("bookings/", views.bookings, name="bookings"),
    path("cart/", views.cart_view, name="cart"),
    path("cart/add/<int:session_id>/", views.cart_add, name="cart_add"),
    path("cart/clear/", views.cart_clear, name="cart_clear"),
    path("about/", views.AboutView.as_view(), name="about"),
    path(
        "rules/",
        TemplateView.as_view(
            template_name="afisha/rules.html",
            extra_context={"page_title": "Правила відвідування кінотеатру"},
        ),
        name="rules",
    ),
    path("movie/<int:film_id>/", views.old_movie_redirect, name="old_movie_redirect"),
]