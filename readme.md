# Quiz Builder

An interactive quiz web app built with Python and Flask. Players choose their
topics, difficulty and number of questions, and get a fresh quiz every time.

## Features

- **Fresh questions:** every quiz gets its questions from The Trivia API.
- **Personalized quizzes:** choose from 10 topics, 3 difficulty levels and 5 to
  20 questions.
- **Live updates:** the score, timer and progress bar change without reloading
  the page.
- **Detailed result:** see your score by topic and review every answer.
- **Focused practice:** start a new quiz on the topics where you made mistakes.
- **Clear error messages:** the app explains problems such as no internet.

## Built with

- Python and Flask
- HTML, JavaScript and Bootstrap 4
- [The Trivia API](https://the-trivia-api.com)

## Run it on your computer

You need Python installed. These commands are for Windows PowerShell:

```powershell
git clone https://github.com/boomi95/quiz_app.git
cd quiz_app
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5005 in your browser.

## Run the tests

```powershell
python test_app.py -v
```

The 9 unit tests cover scoring, time-outs, topic selection and error handling.
They use sample data, so they don't need the internet.

## Project files

| File                   | Purpose                                                    |
| ---------------------- | ---------------------------------------------------------- |
| `app.py`               | Gets the questions, checks the answers and keeps the score |
| `templates/index.html` | The page that players see                                  |
| `test_app.py`          | Unit tests                                                 |
| `requirements.txt`     | Packages the app needs                                     |

## Credits

Questions come from [The Trivia API](https://the-trivia-api.com), licensed under
CC BY-NC 4.0 for non-commercial use.
