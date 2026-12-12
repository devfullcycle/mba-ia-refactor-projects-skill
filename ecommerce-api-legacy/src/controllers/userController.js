const { userIdSchema, validate } = require('./schemas');

class UserController {
  constructor(userService) {
    this.userService = userService;
  }

  async remove(params) {
    const { id } = validate(userIdSchema, params);
    await this.userService.remove(id);
  }
}

module.exports = UserController;
