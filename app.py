import streamlit as st
import pickle
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

movie_df = pickle.load(open("data/movies.pkl", "rb"))
similarity = pickle.load(open("data/similarity.pkl", "rb"))

movies_list = movie_df["title"].tolist()
PLACEHOLDER_POSTER = "https://via.placeholder.com/500x750?text=Poster+Unavailable"


@st.cache_resource(show_spinner=False)
def get_tmdb_session():
  session = requests.Session()
  retry = Retry(
    total=3,
    connect=3,
    read=3,
    backoff_factor=0.8,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"],
  )
  adapter = HTTPAdapter(max_retries=retry)
  session.mount("https://", adapter)
  session.mount("http://", adapter)
  return session

def fetch_poster(movie_id):
  return _fetch_poster(movie_id)


@st.cache_data(show_spinner=False)
def _fetch_poster(movie_id):
  try:
    url = f"https://api.themoviedb.org/3/movie/{movie_id}?language=en-US"
    headers = {
      "accept": "application/json",
      "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJhdWQiOiJjMTk4OTlhNjI1YTZkNDAxN2RlZWUwOTdjNGRkNzE1NiIsIm5iZiI6MTc4MjMyNjEzMy43MDEsInN1YiI6IjZhM2MyMzc1ZjgyZDA0ODUzNTk0OWQxZCIsInNjb3BlcyI6WyJhcGlfcmVhZCJdLCJ2ZXJzaW9uIjoxfQ.D5oFqWWSpgjzsJvn2FS_Kr6SPSvgR-Y0VlfLNeSs0EI"
      }

    response = get_tmdb_session().get(url, headers=headers, timeout=(5, 20))
    response.raise_for_status()
    data = response.json()
    poster_path = data.get("poster_path")

    if not poster_path:
      return PLACEHOLDER_POSTER

    return "https://image.tmdb.org/t/p/original/" + poster_path
  except requests.RequestException:
    return PLACEHOLDER_POSTER
  except Exception:
    return PLACEHOLDER_POSTER


def recommend(movie):
  try:
    movie_index = movie_df[movie_df["title"] == movie].index[0]
    distances = similarity[movie_index]
    movies_list = sorted(list(enumerate(distances)), reverse=True, key=lambda x: x[1])[1:6]
    recommend_movies = []

    for i in movies_list:
      recommend_movies.append(movie_df.iloc[i[0]])

    return recommend_movies
  except IndexError:
    st.error("The selected movie was not found in the dataset.")
    return []
  except Exception as error:
    st.error(f"Could not generate recommendations: {error}")
    return []




st.title("Movie Recommender System")

option = st.selectbox(
    "Select a movie",
    movies_list
)

if st.button('Recommend'):
  recomendations =   recommend(option)

  if not recomendations:
    st.stop()

  cols = st.columns(len(recomendations))

  for col, movie in zip(cols, recomendations):
    with col:
      st.subheader(movie.title)
      poster_url = fetch_poster(movie.movie_id)
      st.image(poster_url, use_container_width=True)
