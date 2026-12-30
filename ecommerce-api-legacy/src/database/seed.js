const { PAYMENT_STATUS } = require('../models/paymentModel');

const SEED_USER = { name: 'Leonan', email: 'leonan@fullcycle.com.br', password: '123' };
const SEED_COURSES = [
    { title: 'Clean Architecture', price: 997.0 },
    { title: 'Docker', price: 497.0 },
];

// Dados de exemplo, gravados apenas quando o banco está vazio.
async function seedDatabase({ db, userModel, courseModel, enrollmentModel, paymentModel, passwordService }) {
    if ((await courseModel.count()) > 0) return;

    const passwordHash = await passwordService.hash(SEED_USER.password);
    await db.transaction(async (tx) => {
        const userId = await userModel.create({ name: SEED_USER.name, email: SEED_USER.email, passwordHash }, tx);

        const courseIds = [];
        for (const course of SEED_COURSES) courseIds.push(await courseModel.create(course, tx));

        const enrollmentId = await enrollmentModel.create({ userId, courseId: courseIds[0] }, tx);
        await paymentModel.create(
            { enrollmentId, amount: SEED_COURSES[0].price, status: PAYMENT_STATUS.PAID },
            tx,
        );
    });
}

module.exports = { seedDatabase };
