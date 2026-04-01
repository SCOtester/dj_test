import pytest
from model_bakery import baker
from rest_framework.test import APIClient
from django.urls import reverse

from students.models import Course, Student


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def course_factory(db):
    def factory(*args, **kwargs):
        students = kwargs.pop('students', None)
        course = baker.make(Course, *args, **kwargs)

        if students is not None:
            course.students.set(students)

        return course

    return factory


@pytest.fixture
def student_factory(db):
    def factory(*args, **kwargs):
        return baker.make(Student, *args, **kwargs)

    return factory

# проверка получения первого курса (retrieve-логика)

@pytest.mark.django_db
def test_retrieve_course(api_client, course_factory):
    course = course_factory(name='Python')

    url = reverse('courses-detail', args=[course.id])
    response = api_client.get(url)

    assert response.status_code == 200
    assert response.data['id'] == course.id
    assert response.data['name'] == 'Python'
    assert url == f'/api/v1/courses/{course.id}/'

# проверка получения списка курсов (list-логика)

@pytest.mark.django_db
def test_retrieve_course_list(api_client, course_factory, student_factory):
    students = student_factory(_quantity=10)
    courses = course_factory(_quantity=5)

    for course in courses:
        course.students.set(students)

    response = api_client.get(reverse('courses-list'))

    assert response.status_code == 200

    expected = [
        {
            'id': course.id,
            'name': course.name,
            'students': [student.id for student in course.students.all()],
        }
        for course in courses
    ]

    assert sorted(response.data, key=lambda x: x['id']) == sorted(expected, key=lambda x: x['id'])

# проверка фильтрации списка курсов по id

@pytest.mark.django_db
def test_filter_course_list_by_id(api_client, course_factory):
    courses = course_factory(_quantity=3)
    target_course = courses[1]

    response = api_client.get(
        reverse('courses-list'),
        data={'id': target_course.id}
    )

    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]['id'] == target_course.id
    assert response.data[0]['name'] == target_course.name

# проверка фильтрации списка курсов по name

@pytest.mark.django_db
def test_filter_course_list_by_name(api_client, course_factory):
    courses = course_factory(_quantity=3)
    target_course = courses[1]

    response = api_client.get(
        reverse('courses-list'),
        data={'name': target_course.name}
    )

    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]['id'] == target_course.id
    assert response.data[0]['name'] == target_course.name

# тест успешного создания курса

@pytest.mark.django_db
def test_create_course(api_client):
    url = reverse("courses-list")
    data = {
        "name": "Python backend",
        "students": [],
    }

    response = api_client.post(url, data=data, format="json")

    assert response.status_code == 201
    assert Course.objects.count() == 1

    course = Course.objects.first()
    assert course.name == "Python backend"

    assert response.data == {
        "id": course.id,
        "name": "Python backend",
        "students": [],
    }

# тест успешного обновления курса

@pytest.mark.django_db
def test_update_course(api_client, course_factory):
    course = course_factory(name="Python backend")

    url = reverse("courses-detail", args=[course.id])
    data = {
        "name": "Java backend",
        "students": [],
    }

    response = api_client.put(url, data=data, format="json")

    assert response.status_code == 200

    course.refresh_from_db()
    assert course.name == "Java backend"

    assert response.data == {
        "id": course.id,
        "name": "Java backend",
        "students": [],
    }

# тест успешного удаления курса

@pytest.mark.django_db
def test_delete_course(api_client, course_factory):
    course = course_factory(name="Python backend")

    url = reverse("courses-detail", args=[course.id])
    response = api_client.delete(url)

    assert response.status_code == 204
    assert not Course.objects.filter(id=course.id).exists()