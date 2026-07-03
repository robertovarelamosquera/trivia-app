import os
import unittest
import json

from flaskr import create_app
from models import db, Question, Category


class TriviaTestCase(unittest.TestCase):
    """This class represents the trivia test case"""

    def setUp(self):
        """Define test variables and initialize app."""
        self.database_name = "trivia_test"
        self.database_path = os.environ.get(
            "TEST_DATABASE_URL",
            "postgresql://{}:{}@{}/{}".format(
                'student', 'student', 'localhost:5432', self.database_name
            ),
        )
        # create_app() calls setup_db() once internally (Flask-SQLAlchemy 3.x
        # raises if db.init_app() runs twice on the same app), so the test
        # database is threaded through test_config rather than calling
        # setup_db() again here.
        self.app = create_app({"database_path": self.database_path})
        self.client = self.app.test_client

    def tearDown(self):
        """Executed after reach test"""
        pass

    # ---------------------------------------------------------------
    # GET /categories
    # ---------------------------------------------------------------

    def test_get_categories_success(self):
        res = self.client().get('/categories')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertTrue(len(data['categories']) > 0)

    # ---------------------------------------------------------------
    # GET /questions
    # ---------------------------------------------------------------

    def test_get_paginated_questions_success(self):
        res = self.client().get('/questions')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertTrue(data['total_questions'] > 0)
        self.assertLessEqual(len(data['questions']), 10)
        self.assertTrue(len(data['categories']) > 0)
        self.assertIsNone(data['current_category'])

    def test_get_questions_beyond_valid_page_404(self):
        res = self.client().get('/questions?page=1000')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 404)
        self.assertFalse(data['success'])
        self.assertEqual(data['message'], 'resource not found')

    # ---------------------------------------------------------------
    # DELETE /questions/<id>
    # ---------------------------------------------------------------

    def test_delete_question_success(self):
        with self.app.app_context():
            question = Question(
                question='Temporary question for deletion test',
                answer='Temporary answer',
                category='1',
                difficulty=1,
            )
            question.insert()
            question_id = question.id

        res = self.client().delete(f'/questions/{question_id}')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertEqual(data['deleted'], question_id)

        with self.app.app_context():
            self.assertIsNone(db.session.get(Question, question_id))

    def test_delete_question_404_if_not_found(self):
        res = self.client().delete('/questions/999999')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 404)
        self.assertFalse(data['success'])

    # ---------------------------------------------------------------
    # POST /questions (create)
    # ---------------------------------------------------------------

    def test_create_question_success(self):
        new_question = {
            'question': 'What is the capital of Spain?',
            'answer': 'Madrid',
            'category': '3',
            'difficulty': 2,
        }
        res = self.client().post('/questions', json=new_question)
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 201)
        self.assertTrue(data['success'])
        self.assertTrue(data['created'])

        with self.app.app_context():
            created = db.session.get(Question, data["created"])
            self.assertIsNotNone(created)
            self.assertEqual(created.answer, 'Madrid')

    def test_create_question_400_if_missing_fields(self):
        res = self.client().post('/questions', json={'question': 'incomplete'})
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 400)
        self.assertFalse(data['success'])

    # ---------------------------------------------------------------
    # POST /questions (search)
    # ---------------------------------------------------------------

    def test_search_questions_with_results(self):
        res = self.client().post('/questions', json={'searchTerm': 'title'})
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertTrue(len(data['questions']) > 0)
        self.assertTrue(data['total_questions'] > 0)

    def test_search_questions_without_results(self):
        res = self.client().post(
            '/questions', json={'searchTerm': 'xyzxyzxyz-no-such-question'}
        )
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertEqual(data['questions'], [])
        self.assertEqual(data['total_questions'], 0)

    # ---------------------------------------------------------------
    # GET /categories/<id>/questions
    # ---------------------------------------------------------------

    def test_get_questions_by_category_success(self):
        res = self.client().get('/categories/1/questions')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertEqual(data['current_category'], 'Science')
        for question in data['questions']:
            self.assertEqual(str(question['category']), '1')

    def test_get_questions_by_category_404_if_not_found(self):
        res = self.client().get('/categories/999999/questions')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 404)
        self.assertFalse(data['success'])

    # ---------------------------------------------------------------
    # POST /quizzes
    # ---------------------------------------------------------------

    def test_quiz_returns_question_for_all_categories(self):
        res = self.client().post(
            '/quizzes',
            json={'previous_questions': [], 'quiz_category': {'id': 0, 'type': 'click'}},
        )
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertIsNotNone(data['question'])

    def test_quiz_returns_question_within_category(self):
        res = self.client().post(
            '/quizzes',
            json={'previous_questions': [], 'quiz_category': {'id': '1', 'type': 'Science'}},
        )
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertIsNotNone(data['question'])
        self.assertEqual(str(data['question']['category']), '1')

    def test_quiz_returns_no_question_when_exhausted(self):
        with self.app.app_context():
            all_ids = [q.id for q in Question.query.filter(Question.category == '1').all()]

        res = self.client().post(
            '/quizzes',
            json={'previous_questions': all_ids, 'quiz_category': {'id': '1', 'type': 'Science'}},
        )
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertIsNone(data['question'])

    def test_quiz_400_without_body(self):
        res = self.client().post('/quizzes', data=None, content_type='application/json')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 400)
        self.assertFalse(data['success'])


# Make the tests conveniently executable
if __name__ == "__main__":
    unittest.main()
