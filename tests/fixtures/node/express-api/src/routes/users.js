const { Router } = require("express");

const router = Router();

router.get("/", (req, res) => res.json([]));
router
  .route("/:id")
  .get((req, res) => res.json({}))
  .delete((req, res) => res.sendStatus(204));

module.exports = router;
