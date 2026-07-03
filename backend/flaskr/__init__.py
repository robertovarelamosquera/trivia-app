import os
from flask import Flask, request, abort, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
import random

from models import setup_db, db, Question, Category

QUESTIONS_PER_PAGE = 10


def paginate_questions(request, selection):
    """Slice a list of Question model instances to the requested page."""
    page = request.args.get('page', 1, type=int)
    start = (page - 1) * QUESTIONS_PER_PAGE
    end = start + QUESTIONS_PER_PAGE
    return [question.format() for question in selection[start:end]]


def create_app(test_config=None):
    # create and configure the app
    app = Flask(__name__)
    if test_config and test_config.get("database_path"):
        setup_db(app, test_config["database_path"])
    else:
        setup_db(app)

    # Allow '*' for origins on every /api/* and non-prefixed route used here.
    CORS(app, resources={r"/*": {"origins": "*"}})

    @app.after_request
    def after_request(response):
        response.headers.add(
            'Access-Control-Allow-Headers', 'Content-Type,Authorization,true'
        )
        response.headers.add(
            'Access-Control-Allow-Methods', 'GET,PATCH,POST,DELETE,OPTIONS'
        )
        return response

    @app.route('/categories')
    def get_categories():
        """Fetch all categories as an {id: type} dictionary."""
        categories = Category.query.order_by(Category.id).all()

        return jsonify({
            'success': True,
            'categories': {category.id: category.type for category in categories},
        })

    @app.route('/questions')
    def get_questions():
        """Fetch a paginated set of questions (10 per page)."""
        selection = Question.query.order_by(Question.id).all()
        current_questions = paginate_questions(request, selection)

        if len(current_questions) == 0:
            abort(404)

        categories = Category.query.order_by(Category.id).all()

        return jsonify({
            'success': True,
            'questions': current_questions,
            'total_questions': len(selection),
            'categories': {category.id: category.type for category in categories},
            'current_category': None,
        })

    @app.route('/questions/<int:question_id>', methods=['DELETE'])
    def delete_question(question_id):
        """Delete a single question by id."""
        question = db.session.get(Question, question_id)

        if question is None:
            abort(404)

        try:
            question.delete()
        except Exception:
            abort(422)

        return jsonify({
            'success': True,
            'deleted': question_id,
        })

    @app.route('/questions', methods=['POST'])
    def create_or_search_questions():
        """Create a new question, or search existing ones if 'searchTerm' is present."""
        body = request.get_json(silent=True)
        if body is None:
            abort(400)

        search_term = body.get('searchTerm')

        if search_term is not None:
            selection = (
                Question.query.filter(Question.question.ilike(f'%{search_term}%'))
                .order_by(Question.id)
                .all()
            )
            return jsonify({
                'success': True,
                'questions': [question.format() for question in selection],
                'total_questions': len(selection),
                'current_category': None,
            })

        question_text = body.get('question')
        answer_text = body.get('answer')
        category = body.get('category')
        difficulty = body.get('difficulty')

        if not question_text or not answer_text or category is None or difficulty is None:
            abort(400)

        try:
            question = Question(
                question=question_text,
                answer=answer_text,
                category=str(category),
                difficulty=difficulty,
            )
            question.insert()
        except Exception:
            abort(422)

        return jsonify({
            'success': True,
            'created': question.id,
        }), 201

    @app.route('/categories/<int:category_id>/questions')
    def get_questions_by_category(category_id):
        """Fetch questions belonging to a single category."""
        category = db.session.get(Category, category_id)

        if category is None:
            abort(404)

        selection = (
            Question.query.filter(Question.category == str(category_id))
            .order_by(Question.id)
            .all()
        )
        current_questions = paginate_questions(request, selection)

        return jsonify({
            'success': True,
            'questions': current_questions,
            'total_questions': len(selection),
            'current_category': category.type,
        })

    @app.route('/quizzes', methods=['POST'])
    def get_quiz_question():
        """Return one random question for the quiz, excluding previously-seen ones."""
        body = request.get_json(silent=True)
        if body is None:
            abort(400)

        previous_questions = body.get('previous_questions', [])
        quiz_category = body.get('quiz_category') or {}
        category_id = quiz_category.get('id')

        query = Question.query
        # id 0 (or missing) means "ALL" categories -- the frontend sends
        # quiz_category={} with no id when "ALL" is chosen.
        if category_id not in (None, 0, '0'):
            query = query.filter(Question.category == str(category_id))
        if previous_questions:
            query = query.filter(Question.id.notin_(previous_questions))

        remaining = query.all()
        question = random.choice(remaining).format() if remaining else None

        return jsonify({
            'success': True,
            'question': question,
        })

    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({
            'success': False,
            'error': 400,
            'message': 'bad request',
        }), 400

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            'success': False,
            'error': 404,
            'message': 'resource not found',
        }), 404

    @app.errorhandler(422)
    def unprocessable(error):
        return jsonify({
            'success': False,
            'error': 422,
            'message': 'unprocessable',
        }), 422

    @app.errorhandler(500)
    def server_error(error):
        return jsonify({
            'success': False,
            'error': 500,
            'message': 'internal server error',
        }), 500

    return app
