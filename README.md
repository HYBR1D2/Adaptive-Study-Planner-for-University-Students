# Adaptive Study Planner

A Django-based web application that helps university students organise their modules, topics, assessments, weekly availability, and study sessions.

The application uses a transparent priority-based scheduling algorithm to create personalised study sessions. It considers assessment urgency, topic difficulty, and student confidence. When a student skips or partially completes a session, the planner recalculates the schedule and attempts to create a replacement session.

## Project Demonstration

[Watch the project demonstration video](https://drive.google.com/file/d/1S985H3SVdz314YwyCvucrc9fZVw1eQ05/view?usp=drive_link)

## Main Features

- Student registration, login, and logout
- Secure separation of each student's data
- Module creation, editing, and deletion
- Topic creation, editing, and deletion
- Difficulty rating from 1 to 5
- Confidence rating from 1 to 5
- Estimated study hours for each topic
- Assessment deadlines, types, and weighting
- Weekly study availability
- Manual study-session creation
- Automatic priority-based scheduling
- Conflict prevention for overlapping sessions
- Adaptive rescheduling after skipped sessions
- Adaptive rescheduling after partially completed sessions
- Actual study-time recording
- Dashboard statistics and progress tracking
- Automated testing

## Technologies Used

- Python 3.12
- Django 6
- SQLite
- HTML5
- CSS3
- Docker
- Docker Compose
- Git and GitHub

## How the Scheduling Algorithm Works

The application calculates a priority score for each topic using three factors:

1. Assessment urgency
2. Low student confidence
3. Topic difficulty

The priority calculation is:

```text
Priority score =
(urgency score × 3)
+ ((6 - confidence) × 2)
+ difficulty
```

The urgency score increases when the nearest assessment deadline is closer.

After calculating the scores, the scheduler:

1. Ranks topics from highest to lowest priority.
2. Converts weekly availability into one-hour study slots.
3. Searches for available slots over the next 14 days.
4. Prevents overlap with scheduled or in-progress sessions.
5. Places each session before its relevant assessment deadline.
6. Avoids creating duplicate future sessions for the same topic.
7. Stores an explanation of the priority calculation with the session.

When a session is marked as skipped or partially completed, the scheduler runs again and attempts to create a replacement session.

## Session Statuses

A study session can have one of the following statuses:

- Scheduled
- In progress
- Completed
- Partially completed
- Skipped

Completed and partially completed sessions can record the actual number of minutes studied.

## Installation with Docker

### Requirements

Install the following software:

- Docker Desktop
- Git

### Clone the repository

```bash
git clone https://github.com/saifwael2007/adaptive-study-planner.git
cd adaptive-study-planner
```

Change the repository address if your GitHub repository uses a different name.

### Build and run the application

```bash
docker compose up --build
```

Open the application in a browser:

```text
http://localhost:8000/
```

### Apply database migrations

```bash
docker compose run --rm web python manage.py migrate
```

### Create an administrator account

```bash
docker compose run --rm web python manage.py createsuperuser
```

The Django administration page is available at:

```text
http://localhost:8000/admin/
```

### Stop the application

```bash
docker compose down
```

## Installation without Docker

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

Activate it on macOS or Linux:

```bash
source .venv/bin/activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

Apply the migrations:

```bash
python manage.py migrate
```

Start the development server:

```bash
python manage.py runserver
```

Open:

```text
http://127.0.0.1:8000/
```

## Running the Automated Tests

Run the tests with Docker:

```bash
docker compose run --rm web python manage.py test
```

Run the tests without Docker:

```bash
python manage.py test
```

The current automated test suite contains 13 tests covering:

- User registration
- Authentication
- Access control
- User-data ownership
- Module management
- Topic-priority calculation
- Availability-slot creation
- Session-overlap prevention
- Automatic schedule generation
- Duplicate-session prevention
- Session completion
- Adaptive rescheduling
- Dashboard statistics

Current result:

```text
Found 13 test(s).
System check identified no issues.
.............
Ran 13 tests

OK
```

## Project Structure

```text
adaptive-study-planner/
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── planner/
│   ├── migrations/
│   ├── templates/
│   │   ├── planner/
│   │   └── registration/
│   ├── admin.py
│   ├── apps.py
│   ├── auth_views.py
│   ├── forms.py
│   ├── models.py
│   ├── services.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
│
├── Dockerfile
├── docker-compose.yml
├── manage.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Main Data Models

### Module

Stores the module name, module code, and owning student.

### Topic

Stores:

- Related module
- Topic name
- Difficulty
- Confidence
- Estimated study hours

### Assessment

Stores:

- Related module
- Assessment title
- Assessment type
- Deadline
- Weighting

### Availability

Stores the days and times when a student is available to study.

### Study Session

Stores:

- Student
- Topic
- Scheduled start and end times
- Session status
- Actual study minutes
- Scheduling notes

## Screenshots

Create a folder named:

```text
docs/images/
```

Add project screenshots using names such as:

```text
dashboard.png
study-sessions.png
topics.png
assessments.png
availability.png
tests-passed.png
```

Then display them in this README using:

```markdown
## Application Screenshots

### Dashboard

![Adaptive Study Planner dashboard](docs/images/dashboard.png)

### Automatic Study Sessions

![Automatically generated study sessions](docs/images/study-sessions.png)

### Automated Tests

![Automated test results](docs/images/tests-passed.png)
```

## Security and Access Control

The application uses Django authentication to protect student information.

Each main query is filtered using the currently authenticated user. This prevents one student from viewing, editing, or deleting another student's modules, availability, or study sessions.

Delete operations use POST requests and CSRF protection.

## Current Limitations

- Study sessions currently use a fixed one-hour duration.
- The automatic planning period is limited to 14 days.
- Notifications and email reminders are not included.
- The project currently uses SQLite.
- Calendar synchronisation is not included.
- The application is intended as a university project prototype rather than a production service.

## Future Improvements

Potential future improvements include:

- Variable study-session durations
- Email reminders and notifications
- Google Calendar integration
- More detailed progress charts
- Mobile-friendly navigation
- Password-reset configuration
- Recurring study goals
- More advanced workload balancing
- Deployment to a public cloud platform
- Recommendations based on previous study behaviour

## Academic Information

**Project title:** Design and Development of an Adaptive Study Planner for University Students

**Module:** UFCFXK-30-3 Digital Systems Project

**Student:** Saif Wael Shehata

**Student number:** 23077325

**Submission date:** 17 July 2026

## Author

**Saif Wael Shehata**

GitHub: [@saifwael2007](https://github.com/saifwael2007)

## Licence

This application was developed for academic purposes. No licence for reuse or redistribution is currently provided.