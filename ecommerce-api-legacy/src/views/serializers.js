const checkoutResult = (enrollment) => ({ msg: 'Sucesso', enrollment_id: enrollment.id });

const financialReport = (courses) =>
  courses.map(({ title, revenue, students }) => ({
    course: title,
    revenue,
    students: students.map(({ name, paid }) => ({ student: name, paid })),
  }));

const userRemoved = () => ({ msg: 'Usuário deletado' });

module.exports = { checkoutResult, financialReport, userRemoved };
