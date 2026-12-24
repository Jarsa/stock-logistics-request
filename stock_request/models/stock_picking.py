# Copyright 2017-2020 ForgeFlow, S.L.
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo import api, fields, models

from .stock_move import ServerAllocations


class StockPicking(models.Model):
    _inherit = "stock.picking"

    stock_request_ids = fields.One2many(
        comodel_name="stock.request",
        string="Stock Requests",
        compute="_compute_stock_request_ids",
    )
    stock_request_count = fields.Integer(
        "Stock Request #", compute="_compute_stock_request_ids"
    )

    @api.depends("move_ids")
    def _compute_stock_request_ids(self):
        for rec in self:
            rec.stock_request_ids = rec.move_ids.mapped("stock_request_ids")
            rec.stock_request_count = len(rec.stock_request_ids)

    def _compute_move_type(self):
        """Follow the policy of the requests, as sale_stock does with the sales.

        There is no dependency on the moves on purpose: the moves trigger it when
        they are assigned to the transfer, so a manual change is not lost when
        validating or creating backorders."""
        res = super()._compute_move_type()
        for picking in self:
            requests = picking.move_ids._get_chain_stock_requests()
            if requests:
                policies = requests.mapped("picking_policy")
                picking.move_type = "direct" if "direct" in policies else "one"
        return res

    def _prepare_return_move_default_values(self, move_id):
        vals = super()._prepare_return_move_default_values(move_id)
        vals["allocation_ids"] = ServerAllocations()
        return vals

    def action_view_stock_request(self):
        """
        :return dict: dictionary value for created view
        """
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "stock_request.action_stock_request_form"
        )

        requests = self.mapped("stock_request_ids")
        if len(requests) > 1:
            action["domain"] = [("id", "in", requests.ids)]
        elif requests:
            action["views"] = [
                (self.env.ref("stock_request.view_stock_request_form").id, "form")
            ]
            action["res_id"] = requests.id
        return action
