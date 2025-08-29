/** @odoo-module **/

import publicWidget from '@web/legacy/js/public/public_widget';
import {renderToElement} from "@web/core/utils/render";


publicWidget.registry.portalMemberPage = publicWidget.Widget.extend({
    selector: '.o_portal_member_sidebar',
    events: {
        'click div.btn.js_delete_member': '_deleteMember',
    },


    init() {
        this._super(...arguments);
        this.rpc = this.bindService("rpc");
        this.orm = this.bindService("orm");
    },

    _deleteMember: async function (ev) {
        var elem = ev.target;
        var member_id = elem.dataset.memberid;
        elem.style.pointerEvents = "none";
        var result = await this.rpc('/my/member_delete/' + member_id)

        if (result) {
            window.location.replace(window.location.origin + "/my/members/");

        } else {
            elem.style.pointerEvents = "auto";
        }

    },

});


publicWidget.registry.registerPage = publicWidget.Widget.extend({
    selector: '.club_event_page',
    events: {
        'change select.select_register_type': '_onchangeTypeRegister',
        'change select.input_register_member': '_onchangeMemberRegister',
        'change select.input_register_calendar_categ': '_onChangeCategory',
        'click .btn.js_second_step': '_onClickShowCalendar',
        'click input.input_calendar_day': '_onClickCalendar',
        'change input.input_option': '_onClickOption',
        'submit form.register_page_form': '_onSubmitRegister',
        'click .js_register_reload': '_registerReload',
    },


    init() {
        this._super(...arguments);
        this.rpc = this.bindService("rpc");
        this.orm = this.bindService("orm");
    },

    _onSubmitRegister: function (ev) {
        const optionsChecked = document.querySelectorAll('input.input_option:checked');
        const calendarChecked = document.querySelectorAll('input.input_calendar_day:checked');
        const errorMsg = document.querySelector('.option_error');

        // If neither an option nor a calendar is selected, show error
        if (optionsChecked.length === 0 && calendarChecked.length === 0) {
            ev.preventDefault();
            if (errorMsg) {
                errorMsg.style.display = 'block';
            }
            return false;
        }

        // Hide the error if validation passes
        if (errorMsg) {
            errorMsg.style.display = 'none';
        }

        return true;
    },


    _registerReload: function (ev) {
        ev.preventDefault();

        const form = ev.currentTarget.closest('form');
        const optionsChecked = document.querySelectorAll('input.input_option:checked');
        const calendarChecked = document.querySelectorAll('input.input_calendar_day:checked');
        const errorMsg = document.querySelector('.option_error');

        if (optionsChecked.length === 0 && calendarChecked.length === 0) {
            if (errorMsg) errorMsg.style.display = 'block';
            return false;
        }

        if (errorMsg) errorMsg.style.display = 'none';

        // Append reload input
        let input = document.createElement("input");
        input.type = "hidden";
        input.name = "reload";
        input.value = "1";
        form.appendChild(input);

        form.submit();
    },


    _onClickOption: async function (ev) {
        var total_inputs = document.querySelectorAll('input.input_option:checked');
        var toUpdate = document.querySelectorAll('.register_value');
        var price_update = 0
        total_inputs.forEach(function (input) {
            price_update += parseFloat(input.dataset.price);

            console.log(input.dataset.price);
        });
        console.log(toUpdate);
        toUpdate.forEach(function (element) {
            element.textContent = price_update;
        });

        console.log('Updated HTML:', toUpdate);
    },

    _onClickCalendar: async function (ev) {
        var total = document.querySelectorAll('input.input_calendar_day:checked').length;
        var event_id = document.querySelector('#event_id').value;
        console.log(total);
        console.log(event_id);
        var result = await this.rpc('/club/get_price_register/' + event_id, {
            'nbr_calendar': total
        });
        console.log(result);
        var toUpdate = document.querySelectorAll('.register_form_prices');

        console.log(toUpdate);
        var newHTML = $(renderToElement('an_ClubMgnt.dynamic_form_register_price', {
            price: result,
        }));
        toUpdate.forEach(function (element) {
            element.outerHTML = newHTML[0].outerHTML;
        });

        console.log('Updated HTML:', toUpdate);
    },

    _memberRegister: function (ev) {
        var elem = ev.target;
        var buttons = document.querySelectorAll('.btn.hidden');
        var calendar = document.querySelector('.row.register_form_row.calendar.hidden');
        calendar.classList.remove('hidden');
        buttons.forEach(function (button) {
            button.classList.remove('hidden');
        });
        elem.classList.add('hidden');
    },


    _onClickShowCalendar: function (ev) {
        var elem = ev.target;
        var buttons = document.querySelectorAll('.btn.hidden');
        var calendar = document.querySelector('.row.register_form_row.calendar.hidden');

        calendar.classList.remove('hidden');
        buttons.forEach(function (button) {
            button.classList.remove('hidden');
        });
        elem.classList.add('hidden');
    },
    _onChangeCategory: function (ev) {
        var elem = ev.target;
        var category = elem.value;
        var calendarToHide = document.querySelector('.calendar_category.show');
        calendarToHide.classList.remove('show');
        calendarToHide.classList.add('hidden');
        var inputs = calendarToHide.querySelectorAll('input.input_calendar_day');
        inputs.forEach(function (input) {
            input.checked = false;
        });

        // Uncheck all options when category changes
        var options = document.querySelectorAll('input.input_option');
        options.forEach(function (opt) {
            opt.checked = false;
        });

        // Reset total price
        var priceDisplay = document.querySelectorAll('.register_value');
        priceDisplay.forEach(function (el) {
            el.textContent = '0';
        });

        var calendarToShow = document.querySelector('.calendar_category.hidden#calendarcategory' + category);
        calendarToShow.classList.add('show');
        calendarToShow.classList.remove('hidden');
    },


    _onchangeTypeRegister: function (ev) {
        var elem = ev.target;

        // 🔒 1. Preserve current dynamic sections before replacing HTML
        var is_subscribed_elems = document.querySelectorAll('.is_subscribed');
        is_subscribed_elems.forEach(function (element) {
            if (element.classList.contains('is_subscribed')) {
                element.classList.remove('is_subscribed');
            }
        });
        var msg = document.querySelector('.already_subscribed_msg');
        if (msg) {
            msg.remove();
        }
        const calendarSection = document.querySelector('.row.register_form_row.calendar');
        const plageSection = document.querySelector('.row.register_form_row.plage');
        const preservedCalendarHTML = calendarSection ? calendarSection.outerHTML : '';
        const preservedPlageHTML = plageSection ? plageSection.outerHTML : '';

        if (elem.value == 'exist') {
            var toShowSelect = document.querySelector('.select_register_member.hidden');
            toShowSelect.classList.remove('hidden')
        }
        if (elem.value == 'new') {
            var toShowSelect = document.querySelector('.select_register_member');
            var form = document.querySelector('form.register_page_form');
            var event_id = document.querySelector('#event_id').value;
            form.action = '/club/register_create/' + event_id
            if (!toShowSelect.classList.contains('hidden')) {
                toShowSelect.classList.add('hidden');
            }
            var selectInputReset = document.querySelector('select.input_register_member');
            selectInputReset.value = '';
            selectInputReset.dispatchEvent(new Event('change'));

            var form = document.querySelector('form.register_page_form');
            var select_inputs = form.querySelectorAll('input');
            select_inputs.forEach(function (input) {
                if (input.id === 'token' || input.id === 'event_id') {
                    console.log('Token found, keeping value intact');
                } else if (input.classList.contains('input_calendar_day')) {
                    // Clear the input value
                    console.log('Calendar found, keeping value intact');
                } else {
                    // Clear the input value
                    input.value = '';
                }
            });

        }

        // 🔄 5. Reinsert preserved calendar and plage sections
        var parentElemt = elem.parentElement.parentElement.parentElement;
        const col12 = parentElemt.querySelector('.col-lg-12');
        const newCalendarElement = preservedCalendarHTML ? $(preservedCalendarHTML)[0] : null;
        const newPlageElement = preservedPlageHTML ? $(preservedPlageHTML)[0] : null;

        const oldCalendar = col12.querySelector('.row.register_form_row.calendar');
        const oldPlage = col12.querySelector('.row.register_form_row.plage');

        if (oldCalendar && newCalendarElement) {
            oldCalendar.replaceWith(newCalendarElement);
        }
        if (oldPlage && newPlageElement) {
            oldPlage.replaceWith(newPlageElement);
        }


        // 🔁 6. Rebind all event handlers to the updated DOM
        new publicWidget.registry.registerPage(null, {el: document.querySelector('.club_event_page')});

    },
    _onchangeMemberRegister: async function (ev) {
        const elem = ev.target;
        const form = document.querySelector('form.register_page_form');

        // 🔒 1. Preserve current dynamic sections before replacing HTML
        const calendarSection = document.querySelector('.row.register_form_row.calendar');
        const plageSection = document.querySelector('.row.register_form_row.plage');
        const preservedCalendarHTML = calendarSection ? calendarSection.outerHTML : '';
        const preservedPlageHTML = plageSection ? plageSection.outerHTML : '';

        // 🔁 2. Reset form values (excluding hidden/calendar)
        form.querySelectorAll('select').forEach(select => {
            const emptyOption = select.querySelector('option[value=""]');
            if (emptyOption) select.value = '';
        });

        form.querySelectorAll('input').forEach(input => {
            if (!['hidden'].includes(input.type) && !input.classList.contains('input_calendar_day')) {
                input.value = '';
            }
        });

        // 🚫 3. Remove previous subscription state/messages
        document.querySelectorAll('.is_subscribed').forEach(el => el.classList.remove('is_subscribed'));
        const msg = document.querySelector('.already_subscribed_msg');
        if (msg) msg.remove();

        let result = false;
        if (elem.value !== '') {
            const event_id = document.querySelector('#event_id').value;
            const url = `/get_member_info/${elem.value}/${event_id}`;
            result = await this.rpc(url);

            // Update form action
            form.action = `/club/register_member/${elem.value}/${event_id}`;
        }

        // 🧩 4. Inject rendered member info HTML
        if (result) {
            const event_id = document.querySelector('#event_id').value;
            const member = result.member;

            const newHTML = $(renderToElement('an_ClubMgnt.dynamic_form_register', {
                id: member.id,
                member_name: member.member_name,
                member_surname: member.member_surname,
                email: member.email,
                mobile: member.mobile,
                phone: member.phone,
                birthday: member.birthday,
                birthplace: member.birthplace,
                street: member.street,
                street_number: member.street_number,
                street2: member.street2,
                zipcode: member.zipcode,
                city: member.city,
                pays: member.pays,
                national_register: member.national_register,
                actual_club: member.actual_club,
                type_mutuel: member.type_mutuel,
                license: member.license,
                assurance: member.assurance,
                position_player: member.position_player,
                allergies: member.allergies,
                pointure: member.pointure,
                taille: member.taille,
                gdpr: member.gdpr,
                image_rights: member.image_rights,
                is_subscribed: member.is_subscribed ? 'true' : 'false',
                row_class: 'row register_form_row informations' + (member.is_subscribed ? ' is_subscribed' : ''),
                event_id: event_id
            }));

            const row_information = document.querySelector('.row.register_form_row.informations');
            row_information.innerHTML = newHTML[0].innerHTML;

            // 🔄 5. Reinsert preserved calendar and plage sections
            var parentElemt = elem.parentElement.parentElement.parentElement;
            const col12 = parentElemt.querySelector('.col-lg-12');
            const newCalendarElement = preservedCalendarHTML ? $(preservedCalendarHTML)[0] : null;
            const newPlageElement = preservedPlageHTML ? $(preservedPlageHTML)[0] : null;

            const oldCalendar = col12.querySelector('.row.register_form_row.calendar');
            const oldPlage = col12.querySelector('.row.register_form_row.plage');

            if (oldCalendar && newCalendarElement) {
                oldCalendar.replaceWith(newCalendarElement);
            }
            if (oldPlage && newPlageElement) {
                oldPlage.replaceWith(newPlageElement);
            }


            // 🔁 6. Rebind all event handlers to the updated DOM
            new publicWidget.registry.registerPage(null, {el: document.querySelector('.club_event_page')});

            // 🧩 7. Update button subscription state
            const continuer_btn = document.querySelector('.btn.btn-primary.js_second_step');
            const final_btn = document.querySelector('.btn.btn-primary.js_register');
            const stage_elem = document.querySelector('.row.register_form_row.plage');
            if (continuer_btn) {
                if (member.is_subscribed) {
                    continuer_btn.classList.add('is_subscribed');
                } else {
                    continuer_btn.classList.remove('is_subscribed');
                }
            }
            if (stage_elem) {
                if (member.is_subscribed) {
                    stage_elem.classList.add('is_subscribed');
                    var reload_btn = document.querySelector('.btn.btn-secondary.js_register_reload');
                    reload_btn.classList.add('is_subscribed');
                } else {
                    stage_elem.classList.remove('is_subscribed');
                }
            }
            if (final_btn) {
                if (member.is_subscribed) {
                    final_btn.classList.add('is_subscribed');
                } else {
                    final_btn.classList.remove('is_subscribed');
                }
            }
        }
    }


});