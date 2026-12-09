from odoo import api, fields, models


class PhoenixDemoRecord(models.Model):
    _name = 'ochre.phoenix.demo.record'
    _description = 'Record created by the demo scenario'

    res_model = fields.Char(required=True, index=True)
    res_id = fields.Integer(required=True)


class PhoenixDemo(models.AbstractModel):
    _name = 'ochre.phoenix.demo'
    _description = 'Demo entry points for the shell'

    @api.model
    def load_demo(self):
        from .. import demo_loader
        from ..hooks import setup_all
        setup_all(self.env)
        return demo_loader.load(self.env)

    @api.model
    def remove_demo(self):
        from .. import demo_loader
        return demo_loader.unload(self.env)
