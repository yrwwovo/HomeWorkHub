from .conftest import login, make_user
from app.models import Enrollment, Student, Submission
from app.extensions import db
from .test_submission import _submit
from app.models import DownloadLog
import zipfile, io, csv
from openpyxl import load_workbook

def test_recovery(client, student, assignment):
    login(client, '202301001', 'Student@2026')
    _submit(client, assignment)
    client.post('/logout')
    login(client, 't001', 'Teacher@2026')
    url = f'/teacher/assignments/{assignment.id}/download?mode='
    r = client.get(url + 'all', buffered=False)
    assert r.status_code == 200
    r.close()
    assert DownloadLog.query.count() == 1
    assert client.get(url + 'new').status_code == 200
    assert client.get(url + 'all').status_code == 200

def test_identical(client, student, assignment, course_class):
    u = make_user('202301002', 'student', 'Student@2026', '李雷')
    s = Student(student_no='202301002', name='李雷', user_id=u.id)
    db.session.add(s)
    db.session.commit()
    db.session.add(Enrollment(class_id=course_class.id, student_id=s.id))
    db.session.commit()
    url = f'/teacher/assignments/{assignment.id}/download'
    for no in ['202301001', '202301002']:
        login(client, no, 'Student@2026')
        assert _submit(client, assignment).status_code == 302
        client.post('/logout')
        login(client, 't001', 'Teacher@2026')
        if no.endswith('1'):
            with zipfile.ZipFile(io.BytesIO(client.get(url + '?mode=all').data)) as z:
                old = z.read(next((n for n in z.namelist() if n.endswith('manifest.csv'))))
            client.post('/logout')
        else:
            assert Submission.query.count() == 2
            assert client.post(url + '-manifest', data={'manifest': (io.BytesIO(old), 'manifest.csv')}).status_code == 200
            assert client.get(url + '?mode=new').status_code == 200

def test_multi(client, student, assignment):
    assignment.max_files = 2
    assignment.naming_template = '{student_no}_{index}'
    db.session.commit()
    login(client, '202301001', 'Student@2026')
    client.post(f'/student/assignments/{assignment.id}/submit', data={'files': [(io.BytesIO(b'%PDF-1.4 a'), 'a.pdf'), (io.BytesIO(b'%PDF-1.4 b'), 'b.pdf')]})
    assert len(Submission.query.one().files) == 2
    client.post('/logout')
    login(client, 't001', 'Teacher@2026')
    with zipfile.ZipFile(io.BytesIO(client.get(f'/teacher/assignments/{assignment.id}/download?mode=all').data)) as z:
        assert len([n for n in z.namelist() if n.endswith('.pdf')]) == 2
        rows = list(csv.DictReader(io.StringIO(z.read('manifest.csv').decode('utf-8-sig'))))
        assert len(rows) == 2
        assert len(set((r['最终文件名'] for r in rows))) == 2
    url = f'/teacher/assignments/{assignment.id}'
    book = load_workbook(io.BytesIO(client.get(url + '/export.xlsx').data))
    assert {row[5].value for row in list(book.active.rows)[-2:]} == {r['最终文件名'] for r in rows}
    assert client.get(url).status_code == 200
    for f in Submission.query.one().files:
        response = client.get(f'/teacher/submissions/{f.submission_id}/download?file_id={f.id}')
        assert response.data in (b'%PDF-1.4 a', b'%PDF-1.4 b')
        response.close()
