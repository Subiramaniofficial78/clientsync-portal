$(function () {
  // Mobile sidebar toggle
  $('#sidebarToggle').on('click', function () {
    $('#portalSidebar').toggleClass('show');
  });

  // AJAX quick task status switcher
  $(document).on('change', '.js-task-status', function () {
    var $select = $(this);
    var url = $select.data('url');
    var csrf = $select.data('csrf');
    var newStatus = $select.val();

    $.ajax({
      url: url,
      method: 'POST',
      headers: { 'X-Requested-With': 'XMLHttpRequest' },
      data: {
        status: newStatus,
        csrfmiddlewaretoken: csrf
      },
      success: function (resp) {
        if (resp.project_progress !== undefined) {
          $('.js-project-progress').text(resp.project_progress + '%');
          $('.js-project-progress-bar').css('width', resp.project_progress + '%');
        }
        $select.closest('.task-card, tr').addClass('border-info');
        setTimeout(function () {
          $select.closest('.task-card, tr').removeClass('border-info');
        }, 700);
      },
      error: function () {
        window.location.reload();
      }
    });
  });

  // Dynamic Invoice Line Items (Django inline formset)
  $('#add-invoice-item').on('click', function () {
    var $totalForms = $('#id_items-TOTAL_FORMS');
    var count = parseInt($totalForms.val(), 10);
    var templateHtml = $('#empty-invoice-item-row').html().replace(/__prefix__/g, count);
    $('#invoice-items-body').append(templateHtml);
    $totalForms.val(count + 1);
    recalcInvoiceTotals();
  });

  function recalcInvoiceTotals() {
    var subtotal = 0;
    $('#invoice-items-body tr.invoice-item-row').each(function () {
      var $row = $(this);
      if ($row.find('input[name$="-DELETE"]').is(':checked')) {
        $row.addClass('opacity-50');
        return;
      }
      $row.removeClass('opacity-50');
      var qty = parseFloat($row.find('input[name$="-quantity"]').val()) || 0;
      var price = parseFloat($row.find('input[name$="-unit_price"]').val()) || 0;
      var lineTotal = qty * price;
      $row.find('.js-line-total').text('$' + lineTotal.toFixed(2));
      subtotal += lineTotal;
    });
    var taxRate = parseFloat($('#id_tax_rate').val()) || 0;
    var tax = subtotal * (taxRate / 100);
    var total = subtotal + tax;
    $('#js-invoice-subtotal').text('$' + subtotal.toFixed(2));
    $('#js-invoice-tax').text('$' + tax.toFixed(2));
    $('#js-invoice-total').text('$' + total.toFixed(2));
  }

  if ($('#invoice-items-body').length) {
    $(document).on(
      'input change',
      '#invoice-items-body input, #id_tax_rate',
      recalcInvoiceTotals
    );
    recalcInvoiceTotals();
  }
});
