class CourseModel {
    constructor(db) {
        this.db = db;
    }

    findActiveById(id) {
        return this.db.get('SELECT id, title, price FROM courses WHERE id = ? AND active = 1', [id]);
    }

    async count() {
        const { total } = await this.db.get('SELECT COUNT(*) AS total FROM courses');
        return total;
    }

    async create({ title, price }, executor = this.db) {
        const { lastID } = await executor.run('INSERT INTO courses (title, price, active) VALUES (?, ?, 1)', [
            title,
            price,
        ]);
        return lastID;
    }

    // Uma linha por matrícula; cursos sem matrícula vêm em uma linha com enrollmentId nulo.
    findAllWithEnrollments() {
        return this.db.all(
            `SELECT courses.id AS courseId,
                    courses.title AS courseTitle,
                    enrollments.id AS enrollmentId,
                    users.name AS studentName,
                    payments.amount AS paymentAmount,
                    payments.status AS paymentStatus
             FROM courses
             LEFT JOIN enrollments ON enrollments.course_id = courses.id
             LEFT JOIN users ON users.id = enrollments.user_id
             LEFT JOIN payments ON payments.enrollment_id = enrollments.id
             ORDER BY courses.id, enrollments.id`,
        );
    }
}

module.exports = { CourseModel };
