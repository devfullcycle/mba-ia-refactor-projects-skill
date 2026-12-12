const { PAYMENT_STATUS } = require('../models/paymentModel');

/** Dados iniciais. Não faz nada se o banco já tiver cursos. */
async function seedDatabase(db, { userPasswordHash }) {
  if (await db.get('SELECT id FROM courses LIMIT 1')) return;

  const user = await db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', [
    'Leonan',
    'leonan@fullcycle.com.br',
    userPasswordHash,
  ]);
  const course = await db.run('INSERT INTO courses (title, price, active) VALUES (?, ?, 1)', ['Clean Architecture', 997]);
  await db.run('INSERT INTO courses (title, price, active) VALUES (?, ?, 1)', ['Docker', 497]);
  const enrollment = await db.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [user.lastID, course.lastID]);
  await db.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)', [enrollment.lastID, 997, PAYMENT_STATUS.PAID]);
}

module.exports = { seedDatabase };
