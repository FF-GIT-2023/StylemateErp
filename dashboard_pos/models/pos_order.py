# -*- coding: utf-8 -*-
################################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#    Copyright (C) 2022-TODAY Cybrosys Technologies (<https://www.cybrosys.com>)
#    Author: Subina P (odoo@cybrosys.com)
#
#    This program is free software: you can modify
#    it under the terms of the GNU Affero General Public License (AGPL) as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
################################################################################
import pytz
from datetime import datetime, time
from odoo import api, models


class PosOrder(models.Model):
    """ Inherited class of pos dashboard to add features of dashboard"""
    _inherit = 'pos.order'


    @api.model
    def get_department(self, dates):
        """ Function to get the order details for the provided date range """
        from_date = dates.get('from_date')
        to_date = dates.get('to_date')
        company_id = self.env.company.id
        user_tz = self.env.user.tz if self.env.user.tz else pytz.UTC

        if not from_date:
            from_date = datetime.today().strftime('%Y-%m-01')  # Default to the first day of the current month
        if not to_date:
            to_date = datetime.today().strftime('%Y-%m-%d')    # Default to today's date

        # Query to get hourly sales within the date range
        query = '''select EXTRACT(hour FROM date_order at time zone 'utc' at time zone '{}') as hour_of_day, 
                   sum(amount_total) from pos_order where 
                   pos_order.company_id = %s and date_order::date between %s and %s
                   group by hour_of_day
                   order by hour_of_day ASC'''.format(user_tz)

        self._cr.execute(query, (company_id, from_date, to_date))
        docs = self._cr.dictfetchall()

        # Process the result to extract order amounts and timestamps
        order = []
        today = []
        for record in docs:
            order.append(record.get('sum'))
            today.append(record.get('hour_of_day'))

        final = [order, today, 'HOURS']  # Label changed to 'HOURS' for hourly sales representation
        return final

    # @api.model
    # def get_department(self, dates):
    #     """ Function to get the order details of company wise"""
    #     from_date = dates.get('from_date')
    #     to_date = dates.get('to_date')
    #     company_id = self.env.company.id
    #     if option == 'pos_hourly_sales':
    #
    #         user_tz = self.env.user.tz if self.env.user.tz else pytz.UTC
    #         query = '''select  EXTRACT(hour FROM date_order at time zone 'utc' at time zone '{}')
    #                    as date_month,sum(amount_total) from pos_order where
    #                    EXTRACT(month FROM date_order::date) = EXTRACT(month FROM CURRENT_DATE)
    #                    AND pos_order.company_id = ''' + str(
    #             company_id) + ''' group by date_month '''
    #         query = query.format(user_tz)
    #         label = 'HOURS'
    #     elif option == 'pos_monthly_sales':
    #         query = '''select  date_order::date as date_month,sum(amount_total) from pos_order where
    #          EXTRACT(month FROM date_order::date) = EXTRACT(month FROM CURRENT_DATE) AND pos_order.company_id = ''' + str(
    #             company_id) + '''  group by date_month '''
    #         label = 'DAYS'
    #     else:
    #         query = '''select TO_CHAR(date_order,'MON')date_month,sum(amount_total) from pos_order where
    #          EXTRACT(year FROM date_order::date) = EXTRACT(year FROM CURRENT_DATE) AND pos_order.company_id = ''' + str(
    #             company_id) + ''' group by date_month'''
    #         label = 'MONTHS'
    #     self._cr.execute(query)
    #     docs = self._cr.dictfetchall()
    #     order = []
    #     for record in docs:
    #         order.append(record.get('sum'))
    #     today = []
    #     for record in docs:
    #         today.append(record.get('date_month'))
    #     final = [order, today, label]
    #     return final

    @api.model
    def get_details(self, dates):
        """ Function to get the payment details"""
        from_date = dates.get('from_date')
        to_date = dates.get('to_date')
        company_id = self.env.company.id
        cr = self._cr

        # Add date range filtering if from_date and to_date are provided
        date_filter = ""
        if from_date:
            date_filter = " and pos_payment.payment_date >= '%s'" % from_date
        if to_date:
            date_filter = " and pos_payment.payment_date <= '%s'" % to_date

        # Payment Details Query with date range filter
        cr.execute(
            """select pos_payment_method.name ->>'en_US', sum(amount) from pos_payment
            inner join pos_payment_method on pos_payment_method.id = pos_payment.payment_method_id
            where pos_payment.company_id = %s %s
            group by pos_payment_method.name
            ORDER BY sum(amount) DESC;""" % (company_id, date_filter)
        )
        payment_details = cr.fetchall()

        # Salesperson Details Query with date range filter
        salesperson_date_filter = ""
        if from_date:
            salesperson_date_filter = " and pos_order.date_order >= '%s'" % from_date
        if to_date:
            salesperson_date_filter = " and pos_order.date_order <= '%s'" % to_date

        cr.execute(
            '''select hr_employee.name, sum(pos_order.amount_paid) as total, count(pos_order.amount_paid) as orders
            from pos_order inner join hr_employee on pos_order.user_id = hr_employee.user_id
            where pos_order.company_id = %s %s
            GROUP BY hr_employee.name
            order by total DESC;''' % (company_id, salesperson_date_filter)
        )
        salesperson = cr.fetchall()

        total_sales = []
        for rec in salesperson:
            rec = list(rec)
            sym_id = rec[1]
            company = self.env.company
            if company.currency_id.position == 'after':
                rec[1] = "%s %s" % (sym_id, company.currency_id.symbol)
            else:
                rec[1] = "%s %s" % (company.currency_id.symbol, sym_id)
            rec = tuple(rec)
            total_sales.append(rec)

        # POS Sessions Information
        sessions = self.env['pos.config'].search([])
        sessions_list = []
        session_states = {
            'opened': 'Opened',
            'opening_control': "Opening Control"
        }
        for session in sessions:
            state = session_states.get(session.pos_session_state, 'Closed')
            sessions_list.append({
                'session': session.name,
                'status': state
            })

        # Formatting Payment Details
        payments = []
        for rec in payment_details:
            rec = list(rec)
            sym_id = rec[1]
            company = self.env.company
            if company.currency_id.position == 'after':
                rec[1] = "%s %s" % (sym_id, company.currency_id.symbol)
            else:
                rec[1] = "%s %s" % (company.currency_id.symbol, sym_id)
            rec = tuple(rec)
            payments.append(rec)

        return {
            'payment_details': payments,
            'salesperson': total_sales,
            'selling_product': sessions_list,
        }

    # @api.model
    # def get_details(self, dates):
    #     """ Function to get the payment details"""
    #     from_date = dates.get('from_date')
    #     to_date = dates.get('to_date')
    #     company_id = self.env.company.id
    #     cr = self._cr
    #     cr.execute(
    #         """select pos_payment_method.name ->>'en_US',sum(amount) from pos_payment inner join pos_payment_method on
    #         pos_payment_method.id=pos_payment.payment_method_id group by pos_payment_method.name ORDER
    #         BY sum(amount) DESC; """)
    #     payment_details = cr.fetchall()
    #     cr.execute(
    #         '''select hr_employee.name,sum(pos_order.amount_paid) as total,count(pos_order.amount_paid) as orders
    #         from pos_order inner join hr_employee on pos_order.user_id = hr_employee.user_id
    #         where pos_order.company_id =''' + str(
    #             company_id) + " " + '''GROUP BY hr_employee.name order by total DESC;''')
    #     salesperson = cr.fetchall()
    #     total_sales = []
    #     for rec in salesperson:
    #         rec = list(rec)
    #         sym_id = rec[1]
    #         company = self.env.company
    #         if company.currency_id.position == 'after':
    #             rec[1] = "%s %s" % (sym_id, company.currency_id.symbol)
    #         else:
    #             rec[1] = "%s %s" % (company.currency_id.symbol, sym_id)
    #         rec = tuple(rec)
    #         total_sales.append(rec)
    #     cr.execute(
    #         '''select DISTINCT(product_template.name) as product_name,sum(qty) as total_quantity from
    #    pos_order_line inner join product_product on product_product.id=pos_order_line.product_id inner join
    #    product_template on product_product.product_tmpl_id = product_template.id  where pos_order_line.company_id =''' + str(
    #             company_id) + ''' group by product_template.id ORDER
    #    BY total_quantity DESC Limit 10 ''')
    #     selling_product = cr.fetchall()
    #     sessions = self.env['pos.config'].search([])
    #     sessions_list = []
    #     dict = {
    #         'opened': 'Opened',
    #         'opening_control': "Opening Control"
    #     }
    #     for session in sessions:
    #         st = dict.get(session.pos_session_state)
    #         if st == None:
    #             sessions_list.append({
    #                 'session': session.name,
    #                 'status': 'Closed'
    #             })
    #         else:
    #             sessions_list.append({
    #                 'session': session.name,
    #                 'status': dict.get(session.pos_session_state)
    #             })
    #     payments = []
    #     for rec in payment_details:
    #         rec = list(rec)
    #         sym_id = rec[1]
    #         company = self.env.company
    #         if company.currency_id.position == 'after':
    #             rec[1] = "%s %s" % (sym_id, company.currency_id.symbol)
    #         else:
    #             rec[1] = "%s %s" % (company.currency_id.symbol, sym_id)
    #         rec = tuple(rec)
    #         payments.append(rec)
    #     return {
    #         'payment_details': payments,
    #         'salesperson': total_sales,
    #         'selling_product': sessions_list,
    #     }

    @api.model
    def get_refund_details(self, dates):
        """ Function to get the Refund details """
        user_tz = pytz.timezone(self.env.user.tz or "UTC")
        from_date_str = dates.get('from_date')
        to_date_str = dates.get('to_date')
        default_date = datetime.today().date()

        # Initialize domains for pos orders and sessions
        session_domain = []
        domain = []

        # Convert from_date and to_date to datetime objects if provided
        if from_date_str:
            from_date = datetime.combine(datetime.strptime(from_date_str, '%Y-%m-%d').date(), time.min)
            local_start_datetime = user_tz.localize(
            datetime.combine(from_date, time.min)
            )
            date_from = local_start_datetime.astimezone(pytz.UTC).replace(tzinfo=None)
            domain.append(('date_order', '>=', from_date_str))
            session_domain.append(('start_at', '>=', from_date_str))
        if to_date_str:
            to_date = datetime.combine(datetime.strptime(to_date_str, '%Y-%m-%d').date(), time.max)
            local_end_datetime = user_tz.localize(
            datetime.combine(to_date, time.max)
            )
            date_to = local_end_datetime.astimezone(pytz.UTC).replace(tzinfo=None)
            domain.append(('date_order', '<=', to_date_str))
            session_domain.append(('start_at', '<=', to_date_str))


        # Search pos orders based on the domain
        print("get_refund_details", "Domain", domain)
        pos_order = self.env['pos.order'].search(domain)

        total = 0
        today_refund_total = 0
        total_order_count = 0
        total_refund_count = 0
        today_sale = 0

        for rec in pos_order:
            # Count today's refunds
            if rec.amount_total < 0.0 and rec.date_order.date() == default_date:
                today_refund_total += 1

            total_sales = rec.amount_total
            total += total_sales
            total_order_count += 1

            # Count today's sales
            if rec.date_order.date() == default_date:
                today_sale += 1

            # Count total refunds
            if rec.amount_total < 0.0:
                total_refund_count += 1

        # Convert total sales to a readable format (e.g., K, M)
        magnitude = 0
        while abs(total) >= 1000:
            magnitude += 1
            total /= 1000.0
        val = '%.2f%s' % (total, ['', 'K', 'M', 'G', 'T', 'P'][magnitude])

        # Search pos sessions based on the session domain
        pos_session = self.env['pos.session'].search(session_domain)
        total_session = len(pos_session)

        return {
            'total_sale': val,
            'total_order_count': total_order_count,
            'total_refund_count': total_refund_count,
            'total_session': total_session,
            'today_refund_total': today_refund_total,
            'today_sale': today_sale,
        }


    # @api.model
    # def get_refund_details(self, dates):
    #     """ Function to get the Refund details"""
    #     from_date = dates.get('from_date')
    #     to_date = dates.get('to_date')
    #     default_date = datetime.today().date()
    #     pos_order = self.env['pos.order'].search([])
    #     total = 0
    #     today_refund_total = 0
    #     total_order_count = 0
    #     total_refund_count = 0
    #     today_sale = 0
    #     a = 0
    #     for rec in pos_order:
    #         if rec.amount_total < 0.0 and rec.date_order.date() == default_date:
    #             today_refund_total = today_refund_total + 1
    #         total_sales = rec.amount_total
    #         total = total + total_sales
    #         total_order_count = total_order_count + 1
    #         if rec.date_order.date() == default_date:
    #             today_sale = today_sale + 1
    #         if rec.amount_total < 0.0:
    #             total_refund_count = total_refund_count + 1
    #     magnitude = 0
    #     while abs(total) >= 1000:
    #         magnitude += 1
    #         total /= 1000.0
    #     # add more suffixes if you need them
    #     val = '%.2f%s' % (total, ['', 'K', 'M', 'G', 'T', 'P'][magnitude])
    #     pos_session = self.env['pos.session'].search([])
    #     total_session = 0
    #     for record in pos_session:
    #         total_session = total_session + 1
    #     return {
    #         'total_sale': val,
    #         'total_order_count': total_order_count,
    #         'total_refund_count': total_refund_count,
    #         'total_session': total_session,
    #         'today_refund_total': today_refund_total,
    #         'today_sale': today_sale,
    #     }

    @api.model
    def get_the_top_customer(self, dates):
        """ To get the top Customer details for a specific date range """
        from_date = dates.get('from_date')
        to_date = dates.get('to_date')
        company_id = self.env.company.id

        # Base query
        query = '''select res_partner.name as customer, pos_order.partner_id, sum(pos_order.amount_paid) as amount_total 
                   from pos_order 
                   inner join res_partner on res_partner.id = pos_order.partner_id 
                   where pos_order.company_id = %s'''

        # Check if from_date and to_date are provided, and append the date filter
        params = [company_id]
        if from_date and to_date:
            query += ''' and pos_order.date_order::date between %s and %s'''
            params.append(from_date)
            params.append(to_date)

        # Add the grouping and ordering
        query += ''' GROUP BY pos_order.partner_id, res_partner.name  
                     ORDER BY amount_total DESC LIMIT 10'''

        # Execute the query with parameters
        self._cr.execute(query, tuple(params))
        docs = self._cr.dictfetchall()

        # Process results
        order = []
        customer = []
        for record in docs:
            order.append(record.get('amount_total'))
            customer.append(record.get('customer'))

        final = [order, customer]
        return final

    # @api.model
    # def get_the_top_customer(self, dates):
    #     """ To get the top Customer details"""
    #     from_date = dates.get('from_date')
    #     to_date = dates.get('to_date')
    #     company_id = self.env.company.id
    #     query = '''select res_partner.name as customer,pos_order.partner_id,sum(pos_order.amount_paid) as amount_total from pos_order
    #     inner join res_partner on res_partner.id = pos_order.partner_id where pos_order.company_id = ''' + str(
    #         company_id) + ''' GROUP BY pos_order.partner_id,
    #     res_partner.name  ORDER BY amount_total  DESC LIMIT 10;'''
    #     self._cr.execute(query)
    #     docs = self._cr.dictfetchall()
    #
    #     order = []
    #     for record in docs:
    #         order.append(record.get('amount_total'))
    #     day = []
    #     for record in docs:
    #         day.append(record.get('customer'))
    #     final = [order, day]
    #     return final

    @api.model
    def get_the_top_products(self, dates):
        """ Function to get the top products based on a date range """
        from_date = dates.get('from_date')
        to_date = dates.get('to_date')
        company_id = self.env.company.id

        query = '''select DISTINCT(product_template.name)->>'en_US' as product_name, sum(qty) as total_quantity 
                   from pos_order_line 
                   inner join product_product on product_product.id = pos_order_line.product_id 
                   inner join product_template on product_product.product_tmpl_id = product_template.id 
                   where pos_order_line.company_id = %s'''

        params = [company_id]

        if from_date and to_date:
            query += ''' and pos_order_line.create_date::date between %s and %s'''
            params.append(from_date)
            params.append(to_date)

        query += ''' group by product_template.id 
                     ORDER BY total_quantity DESC LIMIT 10'''

        self._cr.execute(query, tuple(params))
        top_product = self._cr.dictfetchall()

        total_quantity = [record.get('total_quantity') for record in top_product]
        product_name = [record.get('product_name') for record in top_product]

        final = [total_quantity, product_name]
        return final

    # @api.model
    # def get_the_top_products(self, dates):
    #     """ Function to get the top products"""
    #     from_date = dates.get('from_date')
    #     to_date = dates.get('to_date')
    #     company_id = self.env.company.id
    #     query = '''select DISTINCT(product_template.name)->>'en_US' as product_name,sum(qty) as total_quantity from
    #    pos_order_line inner join product_product on product_product.id=pos_order_line.product_id inner join
    #    product_template on product_product.product_tmpl_id = product_template.id where pos_order_line.company_id = ''' + str(
    #         company_id) + ''' group by product_template.id ORDER
    #    BY total_quantity DESC Limit 10 '''
    #     self._cr.execute(query)
    #     top_product = self._cr.dictfetchall()
    #     total_quantity = []
    #     for record in top_product:
    #         total_quantity.append(record.get('total_quantity'))
    #     product_name = []
    #     for record in top_product:
    #         product_name.append(record.get('product_name'))
    #     final = [total_quantity, product_name]
    #     return final

    @api.model
    def get_the_top_categories(self, dates):
        """ Function to get the top Product categories based on a date range """
        from_date = dates.get('from_date')
        to_date = dates.get('to_date')
        company_id = self.env.company.id

        # Base query
        query = '''select DISTINCT(product_category.complete_name) as product_category, sum(qty) as total_quantity 
                   from pos_order_line 
                   inner join product_product on product_product.id = pos_order_line.product_id  
                   inner join product_template on product_product.product_tmpl_id = product_template.id 
                   inner join product_category on product_category.id = product_template.categ_id 
                   where pos_order_line.company_id = %s'''

        # Parameters to pass into the query
        params = [company_id]

        # Append date filter if from_date and to_date are provided
        if from_date and to_date:
            query += ''' and pos_order_line.create_date::date between %s and %s'''
            params.append(from_date)
            params.append(to_date)

        # Group and order the results
        query += ''' group by product_category.complete_name 
                     ORDER BY total_quantity DESC'''

        # Execute the query with the parameters
        self._cr.execute(query, tuple(params))
        top_product = self._cr.dictfetchall()

        # Process the results
        total_quantity = [record.get('total_quantity') for record in top_product]
        product_categ = [record.get('product_category') for record in top_product]

        final = [total_quantity, product_categ]
        return final

    # @api.model
    # def get_the_top_categories(self, dates):
    #     """ Function to get the top Product categories"""
    #     from_date = dates.get('from_date')
    #     to_date = dates.get('to_date')
    #     company_id = self.env.company.id
    #     query = '''select DISTINCT(product_category.complete_name) as product_category,sum(qty) as total_quantity
    #     from pos_order_line inner join product_product on product_product.id=pos_order_line.product_id  inner join
    #     product_template on product_product.product_tmpl_id = product_template.id inner join product_category on
    #     product_category.id =product_template.categ_id where pos_order_line.company_id = ''' + str(
    #         company_id) + ''' group by product_category ORDER BY total_quantity DESC '''
    #     self._cr.execute(query)
    #     top_product = self._cr.dictfetchall()
    #     total_quantity = []
    #     for record in top_product:
    #         total_quantity.append(record.get('total_quantity'))
    #     product_categ = []
    #     for record in top_product:
    #         product_categ.append(record.get('product_category'))
    #     final = [total_quantity, product_categ]
    #     return final
