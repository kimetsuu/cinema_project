import datetime
import mimetypes
from pathlib import Path
from flask import Blueprint, render_template, request, abort, redirect, url_for, current_app, flash
import flask_login
from . import db, model

bp = Blueprint('main', __name__)

def get_ticket_price(showtime_date):
    day_name = showtime_date.strftime('%A')
    query = db.select(model.Ticket).where(model.Ticket.day == day_name)
    ticket = db.session.execute(query).scalar_one_or_none()
    return ticket.price if ticket else 10.0


def get_taken_seats(showtime):
    taken = set()
    for booking in showtime.bookings:
        if booking.seats:
            taken.update(s.strip() for s in booking.seats.split(",") if s.strip())
    return taken

def load_poster_from_static(poster_name):
    if not poster_name:
        return None, None
    posters_dir = Path(current_app.root_path) / "static" / "posters"
    if not posters_dir.exists():
        return None, None

    candidate = posters_dir / poster_name
    if not candidate.is_file():
        matches = list(posters_dir.glob(f"{poster_name}.*"))
        candidate = matches[0] if matches else None

    if candidate and candidate.is_file():
        mime_type, _ = mimetypes.guess_type(candidate.name)
        return candidate.read_bytes(), (mime_type or "image/jpeg")
    return None, None

def read_uploaded_poster(file_storage):
    if not file_storage or file_storage.filename == '':
        return None, None, None
    data = file_storage.read()
    if len(data) > model.Movie.MAX_POSTER_SIZE:
        return None, None, f'Poster exceeds max size of {model.Movie.MAX_POSTER_SIZE // (1024 * 1024)} MB'
    return data, file_storage.content_type, None

def read_synopsis(form):
    synopsis = form.get('synopsis', '').strip()
    if len(synopsis) > model.Movie.MAX_SYNOPSIS_LENGTH:
        return None, f'Synopsis exceeds max length of {model.Movie.MAX_SYNOPSIS_LENGTH} characters'
    return (synopsis or None), None

'''
def two_week_schedule(movie = None):
    screens = db.session.execute(db.select(model.Screen).order_by(model.Screen.id)).scalars().all()
    if not screens:
        return

    if movie is not None:
        movies = [movie] if movie.status == model.MovieStatus.NOW_SHOWING else []
    else:
        movies = db.session.execute(
            db.select(model.Movie).where(model.Movie.status == model.MovieStatus.NOW_SHOWING)
        ).scalars().all()

    if not movies:
        return

    today = datetime.date.today()
    window_dates = [today + datetime.timedelta(days = offset) for offset in range(14)]
    time_slots = [
        datetime.time(14, 0),
        datetime.time(16, 30),
        datetime.time(19, 0),
        datetime.time(21, 15)
    ]

    added = False
    for m in movies:
        existing_dates = {
            s.date for s in m.showtimes if today <= s.date <= window_dates[-1]
        }
        for day_offset, show_date in enumerate(window_dates):
            if show_date in existing_dates:
                continue
            screen = screens[(m.id + day_offset) % len(screens)]
            slot1 = time_slots[(m.id + day_offset) % 2]
            slot2 = time_slots[2 + ((m.id + day_offset) % 2)]
            db.session.add_all([
                model.Showtime(movie = m, screen = screen, date = show_date, time = slot1),
                model.Showtime(movie = m, screen = screen, date = show_date, time = slot2)
            ])

            added = True

    if added:
        db.session.commit()
'''

def ensure_demo_data():
    existing_ticket = db.session.execute(db.select(model.Ticket).limit(1)).scalar_one_or_none()
    if existing_ticket is None:
        ticket_prices = [
            ('Monday', 8.50),
            ('Tuesday', 8.50),
            ('Wednesday', 6.50),
            ('Thursday', 8.50),
            ('Friday', 8.50),
            ('Saturday', 10.50),
            ('Sunday', 10.50)
            ]
        for day, price in ticket_prices:
            db.session.add(model.Ticket(day = day, price = price))
            db.session.commit()
    
    '''
    existing_movie = db.session.execute(db.select(model.Movie).limit(1)).scalar_one_or_none()
    if existing_movie is not None:
        return
    
    movie_specs = [
        (1, 'Dune Part Two', 166, 'PG-13', 'dune2.jpg', model.MovieStatus.NOW_SHOWING),
        (2, 'Oppenheimer', 180, 'R', 'oppenheimer', model.MovieStatus.NOW_SHOWING),
        (3, 'Project Hail Mary', 156, 'PG-13', 'hail_mary', model.MovieStatus.NOW_SHOWING),
        (4, 'The Hunger Games: Sunrise on the Reaping', 158, 'PG-13', 'hunger_games', model.MovieStatus.NOW_SHOWING),
        (5, 'Dune: Part Three', 165, 'PG-13', 'dune3', model.MovieStatus.NOW_SHOWING),
        (6, 'Children of Blood and Bone', 130, 'PG-13', 'blood_n_bone', model.MovieStatus.NOW_SHOWING),
        (7, 'Sonic the Hedgehog 4', 110, 'PG', 'sonic4', model.MovieStatus.NOW_SHOWING),
        (8, 'Shrek 5', 100, 'PG', 'shrek5', model.MovieStatus.NOW_SHOWING),
        (9, 'Godzilla x Kong: Supernova', 125, 'PG-13', 'godzilla', model.MovieStatus.NOW_SHOWING),
        (10, 'Spider-Man: Across the Spider-Verse', 140, 'PG', None, model.MovieStatus.NOW_SHOWING),
        (11, 'Poor Things', 141, 'R', None, model.MovieStatus.NOW_SHOWING),
        (12, 'The Holdovers', 133, 'R', None, model.MovieStatus.NOW_SHOWING),
        (13, 'Civil War', 109, 'R', None, model.MovieStatus.NOW_SHOWING),
        (14, 'Challengers', 131, 'R', None, model.MovieStatus.NOW_SHOWING),
        (15, 'Inside Out 2', 96, 'PG', None, model.MovieStatus.NOW_SHOWING),
        (16, 'The Batman Part II', 170, 'PG-13', None, model.MovieStatus.UPCOMING),
        (17, 'Avatar: Fire and Ash', 190, 'PG-13', None, model.MovieStatus.UPCOMING),
        (18, 'Beyond the Spider-Verse', 140, 'PG', None, model.MovieStatus.UPCOMING),
        (19, 'The Odyssey', 160, 'PG-13', None, model.MovieStatus.UPCOMING),
        (20, 'Toy Story 5', 105, 'G', None, model.MovieStatus.UPCOMING),
        (21, 'Avengers: Doomsday', 165, 'PG-13', None, model.MovieStatus.UPCOMING),
        (22, 'Star Wars: The Mandalorian & Grogu', 135, 'PG-13', None, model.MovieStatus.UPCOMING),
        (23, 'Inception', 148, 'PG-13', None, model.MovieStatus.ARCHIVED),
        (24, 'The Dark Knight', 152, 'PG-13', None, model.MovieStatus.ARCHIVED),
        (25, 'Interstellar', 169, 'PG-13', None, model.MovieStatus.ARCHIVED),
        (26, 'Parasite', 132, 'R', None, model.MovieStatus.ARCHIVED),
        (27, 'Everything Everywhere All at Once', 139, 'R', None, model.MovieStatus.ARCHIVED),
        (28, 'Whiplash', 106, 'R', None, model.MovieStatus.ARCHIVED),
        (29, 'Blade Runner 2049', 164, 'R', None, model.MovieStatus.ARCHIVED),

        
    ]
    

    movies_by_id = {}
    for m_id, title, duration, rating, poster_name, status in movie_specs:
        data, mime = load_poster_from_static(poster_name)
        movie = model.Movie(
            id = m_id,
            title = title,
            duration = duration,
            age_rating = rating,
            poster_data = data,
            poster_mime_type = mime,
            status = status
        )
        db.session.add(movie)
        movies_by_id[m_id] = movie
        db.session.commit()

    '''

    existing_screen = db.session.execute(db.select(model.Screen).limit(1)).scalar_one_or_none()
    if existing_screen is None:
        db.session.add_all([
            model.Screen(id=1, rows=8, cols=10),
            model.Screen(id=2, rows=6, cols=8),
            model.Screen(id=3, rows=10, cols=12),
        ])
        db.session.commit()
    
    '''
    screen1 = model.Screen(id = 1, rows = 8, cols = 10)
    screen2 = model.Screen(id = 2, rows = 6, cols = 8)
    screen3 = model.Screen(id = 3, rows = 10, cols = 12)
    db.session.add_all([screen1, screen2, screen3])

    today = datetime.date.today()
    tomorrow = today + datetime.timedelta(days = 1)

    
    showtimes = [
        model.Showtime(id = 1, movie = movies_by_id[1], screen = screen1, date = today, time = datetime.time(15, 0)),
        model.Showtime(id = 2, movie = movies_by_id[1], screen = screen1, date = today, time = datetime.time(19, 30)),
        model.Showtime(id = 3, movie = movies_by_id[2], screen = screen2, date = today, time = datetime.time(18, 0)),
        model.Showtime(id = 4, movie = movies_by_id[3], screen = screen2, date = tomorrow, time = datetime.time(16, 15)),
        model.Showtime(id = 5, movie = movies_by_id[2], screen = screen1, date = tomorrow, time = datetime.time(20, 45)),
        model.Showtime(id = 6, movie = movies_by_id[5], screen = screen3, date = today, time = datetime.time(20, 0)),
        model.Showtime(id = 7, movie = movies_by_id[7], screen = screen2, date = today, time = datetime.time(14, 0)),
        model.Showtime(id = 8, movie = movies_by_id[6], screen = screen1, date = tomorrow, time = datetime.time(17, 30)),
        model.Showtime(id = 9, movie = movies_by_id[8], screen = screen3, date = tomorrow, time = datetime.time(12, 30)),
        model.Showtime(id = 10, movie = movies_by_id[9], screen = screen3, date = tomorrow, time = datetime.time(21, 15)),
        model.Showtime(id = 11, movie = movies_by_id[4], screen = screen1, date = today, time = datetime.time(17, 0)),
        model.Showtime(id = 12, movie = movies_by_id[10], screen = screen2, date = today, time = datetime.time(16, 0)),
        model.Showtime(id = 13, movie = movies_by_id[11], screen = screen3, date = today, time = datetime.time(17, 30)),
        model.Showtime(id = 14, movie = movies_by_id[12], screen = screen2, date = today, time = datetime.time(20, 30)),
        model.Showtime(id = 15, movie = movies_by_id[13], screen = screen1, date = tomorrow, time = datetime.time(15, 0)),
        model.Showtime(id = 16, movie = movies_by_id[14], screen = screen2, date = tomorrow, time = datetime.time(19, 0)),
        model.Showtime(id = 17, movie = movies_by_id[15], screen = screen3, date = tomorrow, time = datetime.time(15, 30)),
    ]
    
    db.session.add_all(showtimes)
    db.session.commit()
    '''

@bp.route('/showtimes/add', methods = ['GET', 'POST'])
@flask_login.login_required
def add_showtime():
    if not flask_login.current_user.is_manager:
        abort(403, 'Only managers can add showtimes')

    ensure_demo_data()
    movies = db.session.execute(
        db.select(model.Movie)
        .where(model.Movie.status == model.MovieStatus.NOW_SHOWING)
        .order_by(model.Movie.title)
    ).scalars().all()
    screens = db.session.execute(
        db.select(model.Screen).order_by(model.Screen.id)
    ).scalars().all()

    today = datetime.date.today()
    error = None

    if request.method == 'POST':
        movie_id = request.form.get('movie_id', type = int)
        screen_id = request.form.get('screen_id', type = int)
        date_str = request.form.get('date', '').strip()
        time_str = request.form.get('time', '').strip()

        movie = db.session.get(model.Movie, movie_id) if movie_id else None
        screen = db.session.get(model.Screen, screen_id) if screen_id else None

        try:
            show_date = datetime.date.fromisoformat(date_str)
            show_time = datetime.time.fromisoformat(time_str)
        except ValueError:
            show_date, show_time = None, None

        if not movie or not screen or not show_date or not show_time:
            error = 'Please select a valid movie, screen, date and time'
        elif show_date < today:
            error = 'Showtime date cannot be in the past'
        else:
            showtime = model.Showtime(
                movie = movie,
                screen = screen,
                date = show_date,
                time = show_time,
            )
            db.session.add(showtime)
            db.session.commit()
            return redirect(url_for('main.showtimes'))

    return render_template(
        'showtime_form.html',
        movies = movies,
        screens = screens,
        today = today.isoformat(),
        error = error)


@bp.route('/showtime/<int:showtime_id>/delete', methods = ['GET', 'POST'])
@flask_login.login_required
def delete_showtime(showtime_id):
    if not flask_login.current_user.is_manager:
        abort(403, 'Only managers can delete showtimes')

    showtime = db.get_or_404(model.Showtime, showtime_id)
    if showtime.bookings:
        flash('Cannot delete a showtime that already has a booking')
        return redirect(url_for('main.showtimes'))

    db.session.delete(showtime)
    db.session.commit()
    return redirect(url_for('main.showtimes'))


@bp.route('/movies/add', methods = ['GET', 'POST'])
@flask_login.login_required
def add_movie():
    if not flask_login.current_user.is_manager:
        abort(403, 'Only managers can add movies')

    error = None
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        age_rating = request.form.get('age_rating', '').strip()
        status_name = request.form.get('status', 'NOW_SHOWING')

        try:
            duration = int(request.form.get('duration', 0))
        except ValueError:
            duration = 0

        data, mime, poster_error = read_uploaded_poster(request.files.get('poster'))
        synopsis, synopsis_error = read_synopsis(request.form)          # NEW


        if not title or duration <= 0 or not age_rating:
            error = 'Please provide a valid title, duration and age rating'
        elif poster_error:
            error = poster_error
        elif synopsis_error:                                            # NEW
            error = synopsis_error                                      # NEW
        elif status_name not in model.MovieStatus.__members__:
            error = 'Invalid movie status'
        else:
            movie = model.Movie(
                title = title,
                duration = duration,
                age_rating = age_rating,
                status = model.MovieStatus[status_name],
                poster_data = data,
                poster_mime_type = mime,
                synopsis = synopsis, # NEW
            )
            db.session.add(movie)
            db.session.commit()
            #two_week_schedule(movie)
            return redirect(url_for('main.index'))

    return render_template(
        'movie_form.html',
        movie = None,
        statuses = model.MovieStatus,
        error = error
    )


@bp.route('/movie/<int:movie_id>/edit', methods = ['GET', 'POST'])
@flask_login.login_required
def edit_movie(movie_id):
    if not flask_login.current_user.is_manager:
        abort(403, 'Only managers can edit movies')

    movie = db.get_or_404(model.Movie, movie_id)
    error = None

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        age_rating = request.form.get('age_rating', '').strip()
        status_name = request.form.get('status', 'NOW_SHOWING')

        try:
            duration = int(request.form.get('duration', 0))
        except ValueError:
            duration = 0

        data, mime, poster_error = read_uploaded_poster(request.files.get('poster'))
        synopsis, synopsis_error = read_synopsis(request.form)          # NEW


        if not title or duration <= 0 or not age_rating:
            error = 'Please provide a valid title, duration, and age rating'
        elif poster_error:
            error = poster_error
        elif synopsis_error:                                            # NEW
            error = synopsis_error                                      # NEW
        elif status_name not in model.MovieStatus.__members__:
            error = 'Invalid movie status'
        else:
            movie.title = title
            movie.duration = duration
            movie.age_rating = age_rating
            movie.status = model.MovieStatus[status_name]
            movie.synopsis = synopsis  # NEW
            if data is not None:
                movie.poster_data = data
                movie.poster_mime_type = mime
            db.session.commit()
            return redirect(url_for('main.index'))

    return render_template(
        'movie_form.html',
        movie = movie,
        statuses = model.MovieStatus,
        error = error,
    )

@bp.route('/movie/<int:movie_id>/delete', methods = ['POST'])
@flask_login.login_required
def delete_movie(movie_id):
    if not flask_login.current_user.is_manager:
        abort(403, 'Only managers can delete movies')

    movie = db.get_or_404(model.Movie, movie_id)

    if any(showtime.bookings for showtime in movie.showtimes):
        flash('Cannot delete this movie, set status to "ARCHIVED" first')
        return redirect(url_for('main.index'))

    for showtime in list(movie.showtimes):
        db.session.delete(showtime)

    db.session.delete(movie)
    db.session.commit()
    return redirect(url_for('main.index'))

@bp.route('/movie/<int:movie_id>/synopsis/delete', methods = ['POST'])
@flask_login.login_required
def delete_movie_synopsis(movie_id):
    if not flask_login.current_user.is_manager:
        abort(403, 'Only managers can delete synopses')

    movie = db.get_or_404(model.Movie, movie_id)
    movie.synopsis = None
    db.session.commit()
    return redirect(url_for('main.movie_detail', movie_id = movie.id))
    

@bp.route('/showtime/<int:showtime_id>/book', methods = ['GET', 'POST'])
@flask_login.login_required
def book_showtime(showtime_id):
    showtime = db.session.get(model.Showtime, showtime_id)
    taken_seats = get_taken_seats(showtime)
    unit_price = get_ticket_price(showtime.date)
    row_labels = [chr(65 + r) for r in range(showtime.screen.rows)]
    error = None

    if request.method == 'POST':
        selected_seats = request.form.getlist('seats')
        if not selected_seats:
            error = 'Please select at least one seat'
        elif any(seat in taken_seats for seat in selected_seats):
            error = 'One or more of your selected seat were already taken. Try again'
        else:
            booking = model.Booking(
                user = flask_login.current_user,
                showtime = showtime,
                number_of_seats = len(selected_seats),
                seats = ','.join(selected_seats),
                total_price = round(len(selected_seats) * unit_price, 2)
            )
            db.session.add(booking)
            db.session.commit()
            return redirect(url_for('main.my_bookings'))

    return render_template(
        'book.html',
        showtime = showtime,
        row_labels = row_labels,
        taken_seats = taken_seats,
        unit_price = unit_price,
        error = error
    )

@bp.route("/bookings")
@flask_login.login_required
def my_bookings():
    query = (
        db.select(model.Booking)
        .where(model.Booking.user_id == flask_login.current_user.id)
        .order_by(model.Booking.id.desc())
    )
    bookings = db.session.execute(query).scalars().all()
    return render_template("bookings.html", bookings=bookings)

# cancel booking
@bp.route('/bookings/<int:booking_id>/cancel', methods = ['POST'])
@flask_login.login_required
def cancel_booking(booking_id):
    booking = db.session.get(model.Booking, booking_id)
    db.session.delete(booking)
    db.session.commit()
    return redirect(url_for('main.my_bookings'))

@bp.route("/")
def index():
    ensure_demo_data()
    query = db.select(model.Movie).order_by(model.Movie.id)
    all_movies = db.session.execute(query).scalars().all()

    now_showing = [m for m in all_movies if m.status == model.MovieStatus.NOW_SHOWING]
    upcoming = [m for m in all_movies if m.status == model.MovieStatus.UPCOMING]
    archived = [m for m in all_movies if m.status == model.MovieStatus.ARCHIVED]

    return render_template(
        'index.html',
        now_showing = now_showing,
        upcoming = upcoming,
        statuses = model.MovieStatus,
        archived = archived
    )

@bp.route('/movie/<int:movie_id>')
def movie_detail(movie_id):
    movie = db.get_or_404(model.Movie, movie_id)
    is_manager = flask_login.current_user.is_authenticated and flask_login.current_user.is_manager
    if movie.status == model.MovieStatus.ARCHIVED and not is_manager:
        abort(404)
    return render_template('movie_detail.html', movie = movie)

@bp.route("/showtimes")
def showtimes():
    ensure_demo_data()
    #two_week_schedule()

    today = datetime.date.today()
    #end_date = today + datetime.timedelta(days = 13)
    movie_id = request.args.get('movie_id', type = int)
    selected_movie = None

    query = (
        db.select(model.Showtime)
        .join(model.Showtime.movie)
        .where(model.Movie.status == model.MovieStatus.NOW_SHOWING,
               model.Showtime.date >= today).order_by(model.Showtime.date, model.Showtime.time)
    )

    if movie_id is not None:
        selected_movie = db.get_or_404(model.Movie, movie_id)
        query = query.where(model.Showtime.movie_id == movie_id)

    showtimes_list = db.session.execute(query).scalars().all()

    by_date = {}
    for s in showtimes_list:
        by_date.setdefault(s.date, []).append(s)
    return render_template('showtimes.html', by_date = by_date, selected_movie = selected_movie)


@bp.route("/movie/<int:movie_id>/status", methods=["POST"])
@flask_login.login_required
def update_movie_status(movie_id):
    if flask_login.current_user.role != model.UserRole.MANAGER:
        abort(403, "Only managers can change movie status")

    movie = db.get_or_404(model.Movie, movie_id)
    new_status = request.form.get("status")
    try:
        movie.status = model.MovieStatus[new_status]
    except KeyError:
        abort(400, "Invalid movie status")

    db.session.commit()
    #two_week_schedule(movie)
    return redirect(url_for("main.index"))


@bp.route("/movie/<int:movie_id>/poster")
def movie_poster(movie_id):
    movie = db.get_or_404(model.Movie, movie_id)
    if not movie.poster_data:
        abort(404, f"Movie {movie_id} does not have a poster")
    return (
        movie.poster_data,
        200,
        {"Content-Type": movie.poster_mime_type},
    )


@bp.route("/movie/<int:movie_id>/poster/update", methods=["POST"])
@flask_login.login_required
def update_movie_poster(movie_id):
    if flask_login.current_user.role != model.UserRole.MANAGER:
        abort(403, 'Only managers can update the posters')

    movie = db.get_or_404(model.Movie, movie_id)
    if (
        "poster" not in request.files
        or not request.files["poster"]
        or request.files["poster"].filename == ""
    ):
        abort(400, "No poster file provided")
    poster_file = request.files["poster"]
    data = poster_file.read()
    if len(data) > model.Movie.MAX_POSTER_SIZE:
        abort(
            400,
            f"File size exceeds maximum limit of {model.Movie.MAX_POSTER_SIZE} bytes",
        )
    movie.poster_data = data
    movie.poster_mime_type = poster_file.content_type
    db.session.commit()
    return redirect(url_for("main.index"))

def ensure_food_data():
    first = db.session.execute(db.select(model.FoodDrink).limit(1)).scalar_one_or_none()
    if first is None:
        items = [
            ('Popcorn Small', 4.50),
            ('Popcorn Medium', 5.50),
            ('Popcorn Large', 6.50),
            ('Chips Small', 3.50),
            ('Chips Medium', 4.50),
            ('Chips Large', 5.50),
            ('Nachos with Cheese', 5.00),
            ('Hot Dog', 5.50),
            ('Cola', 3.50),
            ('Orange Soda', 3.50),
            ('Sprite', 3.50),
            ('Water', 2.00),
            ('Popcorn Medium + Drink Combo', 8.50),
        ]
        for name, price in items:
            db.session.add(model.FoodDrink(name = name, price = price))
        db.session.commit()

    foods = db.session.execute(db.select(model.FoodDrink)).scalars().all()
    showtimes = db.session.execute(db.select(model.Showtime)).scalars().all()
    for showtime in showtimes:
        if not showtime.food_drinks:
            showtime.food_drinks = list(foods)
    db.session.commit()


@bp.route('/bookings/<int:booking_id>/food', methods = ['GET', 'POST'])
@flask_login.login_required
def booking_food(booking_id):
    ensure_food_data()
    booking = db.get_or_404(model.Booking, booking_id)
    if booking.user_id != flask_login.current_user.id:
        abort(403)

    foods = booking.showtime.food_drinks
    error = None

    if request.method == 'POST':
        lines = []
        for food in foods:
            try:
                qty = int(request.form.get(f'qty_{food.id}', 0))
            except ValueError:
                qty = 0
            if qty > 0:
                lines.append(model.BookingFood(food = food, quantity = min(qty, 20), unit_price = food.price))

        if not lines:
            error = 'Please select at least one item'
        else:
            booking.food_orders.extend(lines)
            db.session.commit()
            return redirect(url_for('main.my_bookings'))

    return render_template('booking_food.html', booking = booking, foods = foods, error = error)

@bp.route('/food', methods = ['GET', 'POST'])
@flask_login.login_required
def manage_food():
    if flask_login.current_user.role != model.UserRole.MANAGER:
        abort(403, 'Only managers can manage food')

    error = None
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        try:
            price = round(float(request.form.get('price', 0)), 2)
        except ValueError:
            price = 0

        data, mime, image_error = read_uploaded_poster(request.files.get('image'))

        if not name or price <= 0:
            error = 'Please provide a valid name and price'
        elif image_error:
            error = image_error
        else:
            food = model.FoodDrink(name = name, price = price, image_data = data, image_mime_type = mime)
            db.session.add(food)
            for showtime in db.session.execute(db.select(model.Showtime)).scalars().all():
                showtime.food_drinks.append(food)
            db.session.commit()
            return redirect(url_for('main.manage_food'))

    foods = db.session.execute(db.select(model.FoodDrink).order_by(model.FoodDrink.id)).scalars().all()
    return render_template('food_manage.html', foods = foods, error = error)


@bp.route('/food/<int:food_id>/edit', methods = ['POST'])
@flask_login.login_required
def edit_food(food_id):
    if flask_login.current_user.role != model.UserRole.MANAGER:
        abort(403, 'Only managers can edit food')

    food = db.get_or_404(model.FoodDrink, food_id)
    name = request.form.get('name', '').strip()
    try:
        price = round(float(request.form.get('price', 0)), 2)
    except ValueError:
        price = 0

    data, mime, image_error = read_uploaded_poster(request.files.get('image'))

    if not name or price <= 0:
        flash('Please provide a valid name and price')
    elif image_error:
        flash(image_error)
    else:
        food.name = name
        food.price = price
        if data is not None:
            food.image_data = data
            food.image_mime_type = mime
        db.session.commit()
    return redirect(url_for('main.manage_food'))


@bp.route('/food/<int:food_id>/delete', methods = ['POST'])
@flask_login.login_required
def delete_food(food_id):
    if flask_login.current_user.role != model.UserRole.MANAGER:
        abort(403, 'Only managers can delete food')

    food = db.get_or_404(model.FoodDrink, food_id)

    already_ordered = db.session.execute(
        db.select(model.BookingFood).where(model.BookingFood.food == food).limit(1)
    ).scalar_one_or_none()
    if already_ordered is not None:
        flash('Cannot delete a product that has already been ordered')
        return redirect(url_for('main.manage_food'))

    food.showtimes.clear()
    db.session.delete(food)
    db.session.commit()
    return redirect(url_for('main.manage_food'))


@bp.route('/food/<int:food_id>/image')
def food_image(food_id):
    food = db.get_or_404(model.FoodDrink, food_id)
    if not food.image_data:
        abort(404, f'Food {food_id} does not have an image')
    return (
        food.image_data,
        200,
        {'Content-Type': food.image_mime_type},
    )

