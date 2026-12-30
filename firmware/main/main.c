#include <inttypes.h>

#include "esp_err.h"
#include "esp_flash.h"
#include "esp_log.h"

#include "board.h"

static const char *const TAG = "pulse";

void app_main(void)
{
    uint32_t flash_size;
    ESP_ERROR_CHECK(esp_flash_get_physical_size(NULL, &flash_size));

    ESP_LOGI(TAG, "%s flash: %" PRIu32 " bytes", PULSE_BOARD_NAME, flash_size);
    ESP_ERROR_CHECK(flash_size >= PULSE_BOARD_MIN_FLASH_BYTES
                        ? ESP_OK
                        : ESP_ERR_INVALID_SIZE);

    ESP_LOGI(TAG, "Pulse firmware started");
}
