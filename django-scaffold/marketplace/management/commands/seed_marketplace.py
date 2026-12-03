from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from marketplace.models import Product, ProjectTutorial


RETIRED_DEMO_SLUGS = [
    'ripple-stoneware-mug', 'field-notes-set', 'everyday-linen-tote', 'arc-brass-cuff',
    'small-batch-olive-oil', 'quiet-hours-candle', 'sunday-market-basket', 'everyday-silver-hoops',
    'esp32-devkitc-v4', 'esp32-s3-dev-board', 'esp32-c3-mini-board',
    'temperature-controlled-soldering-station', 'fine-point-soldering-iron',
    'lead-free-solder-wire', 'esd-safe-silicone-work-mat', 'esp32-soldering-starter-kit',
    'usb-c-data-blocker', 'esp32-s3-iot-lab-board', 'fido2-usb-a-security-key',
    'fido2-usb-c-security-key',
]

PRODUCTS = [
    {'name': 'FIDO2 USB Security Key', 'slug': 'fido2-usb-security-key', 'maker': 'Blue Trestle Security', 'category': Product.Category.AUTH, 'price': '32.00', 'stock': 24, 'featured': True, 'image_url': 'marketplace/images/fido2-security-key.png', 'image_alt': 'FIDO2-capable USB hardware security key', 'description': 'A hardware security key for phishing-resistant sign-in with compatible FIDO2 and WebAuthn services. Check account and device compatibility before ordering.'},
    {'name': 'U2F USB Security Key', 'slug': 'u2f-usb-security-key', 'maker': 'Blue Trestle Security', 'category': Product.Category.AUTH, 'price': '28.00', 'stock': 19, 'featured': True, 'image_url': 'marketplace/images/u2f-security-key.jpg', 'image_alt': 'USB hardware token used for account authentication', 'description': 'A compact hardware key for adding a second factor to supported accounts. Designed for personal account protection and approved organizational rollouts.'},
    {'name': 'Ethernet Cable & Link Tester', 'slug': 'ethernet-cable-link-tester', 'maker': 'Linecheck', 'category': Product.Category.DIAGNOSTICS, 'price': '26.00', 'stock': 12, 'featured': True, 'image_url': 'marketplace/images/cat5-crimp-tools.jpg', 'image_alt': 'RJ45 cable tester, stripper, and crimping tools', 'description': 'A basic continuity and wire-map tester for checking your own patch cables and lab wiring. For troubleshooting and inventory, not intercepting network traffic.'},
    {'name': 'Cat5e/Cat6 Pass-Through Crimper', 'slug': 'cat5e-cat6-passthrough-crimper', 'maker': 'Blue Trestle select', 'category': Product.Category.DIAGNOSTICS, 'price': '59.00', 'stock': 8, 'featured': True, 'image_url': 'marketplace/images/cat5-crimp-tools.jpg', 'image_alt': 'Real RJ45 cable crimping and termination tools', 'description': 'A ratcheting pass-through crimper for Cat5e and Cat6 cable work. Verify plug style, conductor gauge, and shielded versus unshielded compatibility before purchase; connector and tool systems are not universally interchangeable.'},
    {'name': 'ESP32 Dev Board', 'slug': 'esp32-dev-board', 'maker': 'Espressif-compatible', 'category': Product.Category.IOT, 'price': '12.90', 'stock': 30, 'featured': True, 'image_url': 'marketplace/images/esp32-dev-board.jpg', 'image_alt': 'ESP32 development board photographed from above', 'description': 'A Wi-Fi and Bluetooth development board for connected prototypes, sensor projects, and controlled IoT security labs. Verify the listed board revision and pinout.'},
    {'name': 'ESP-WROOM-32 DevKit Board', 'slug': 'esp-wroom-32-devkit-board', 'maker': 'Espressif-compatible', 'category': Product.Category.IOT, 'price': '15.50', 'stock': 18, 'featured': False, 'image_url': 'marketplace/images/esp32-wroom-module.jpg', 'image_alt': 'ESP-WROOM-32 module mounted on an ESP32 development board', 'description': 'A Wi-Fi and Bluetooth module mounted on a development board for learning embedded networking and testing devices in an isolated lab you own or are authorized to assess.'},
    {'name': 'Temperature-Controlled Soldering Station', 'slug': 'temperature-controlled-soldering-station', 'maker': 'Benchcraft', 'category': Product.Category.BENCH, 'price': '64.00', 'stock': 7, 'featured': False, 'image_url': 'marketplace/images/soldering-station.jpg', 'image_alt': 'DIY electronics soldering station, representative image', 'description': 'A compact adjustable station for through-hole and light electronics work. Includes an iron, stand, brass-wool tip cleaner, and power lead.'},
    {'name': 'Electronics Workbench Starter Set', 'slug': 'electronics-workbench-starter-set', 'maker': 'Benchcraft', 'category': Product.Category.BENCH, 'price': '21.00', 'stock': 11, 'featured': False, 'image_url': 'marketplace/images/electronics-workbench.jpg', 'image_alt': 'Electronics hobbyist workbench with tools and test equipment', 'description': 'A practical bench starter set for organizing small components and basic electronics work. Check ESD ratings and grounding details on the exact supplied mat before handling sensitive hardware.'},
    {'name': 'Lead-Free Solder Wire, 100 g', 'slug': 'lead-free-solder-wire', 'maker': 'Circuit Supply Co.', 'category': Product.Category.BENCH, 'price': '13.50', 'stock': 25, 'featured': False, 'image_url': 'marketplace/images/soldering-station.jpg', 'image_alt': 'Representative soldering-bench image; the supplied item is solder wire', 'description': 'Fine 0.8 mm lead-free solder wire for electronics assembly and repair. Keep the work area ventilated and use appropriate fume extraction.'},
    {'name': 'USB-C FIDO2 Security Key', 'slug': 'usb-c-fido2-security-key', 'maker': 'Blue Trestle Security', 'category': Product.Category.AUTH, 'price': '38.00', 'stock': 18, 'featured': True, 'image_url': 'marketplace/images/fido2-security-key.png', 'image_alt': 'Representative USB-C hardware security key', 'description': 'A representative USB-C hardware security key for FIDO2/WebAuthn sign-in. Verify connector, NFC, and account compatibility before purchase.'},
    {'name': 'Backup Passkey Keyring', 'slug': 'backup-passkey-keyring', 'maker': 'Blue Trestle Security', 'category': Product.Category.AUTH, 'price': '24.00', 'stock': 22, 'featured': False, 'image_url': 'marketplace/images/u2f-security-key.jpg', 'image_alt': 'Representative compact authentication key', 'description': 'A compact, ownership-only backup authentication key for account recovery. Exact certification and recovery support vary by provider.'},
    {'name': 'Authentication Key NFC Edition', 'slug': 'authentication-key-nfc-edition', 'maker': 'Blue Trestle Security', 'category': Product.Category.AUTH, 'price': '44.00', 'stock': 14, 'featured': False, 'image_url': 'marketplace/images/fido2-security-key.png', 'image_alt': 'Representative NFC and USB authentication key', 'description': 'A representative multi-interface security key. Confirm NFC, USB, and PIN support against the devices and services you control.'},
    {'name': 'Account Recovery Security Key Pack', 'slug': 'account-recovery-security-key-pack', 'maker': 'Blue Trestle Security', 'category': Product.Category.AUTH, 'price': '58.00', 'stock': 10, 'featured': False, 'image_url': 'marketplace/images/u2f-security-key.jpg', 'image_alt': 'Representative pair of account recovery keys', 'description': 'A two-key account recovery pairing for defensive sign-in plans. Register keys separately and keep recovery codes in secure locations.'},
    {'name': 'USB-A U2F Key Slim', 'slug': 'usb-a-u2f-key-slim', 'maker': 'Blue Trestle Security', 'category': Product.Category.AUTH, 'price': '21.00', 'stock': 20, 'featured': False, 'image_url': 'marketplace/images/u2f-security-key.jpg', 'image_alt': 'Representative slim USB-A authentication key', 'description': 'A representative USB-A second-factor key for legacy U2F services. Verify browser, OS, and service support before ordering.'},
    {'name': 'Privacy Shutter USB Cover', 'slug': 'privacy-shutter-usb-cover', 'maker': 'Blue Trestle Privacy', 'category': Product.Category.PRIVACY, 'price': '8.50', 'stock': 40, 'featured': False, 'image_url': 'marketplace/images/u2f-security-key.jpg', 'image_alt': 'Representative small USB privacy accessory', 'description': 'A representative protective USB cover for unused laptop and lab ports. This accessory does not add authentication or encryption.'},
    {'name': 'Cable Port Dust Kit', 'slug': 'cable-port-dust-kit', 'maker': 'Blue Trestle Privacy', 'category': Product.Category.PRIVACY, 'price': '11.00', 'stock': 36, 'featured': False, 'image_url': 'marketplace/images/cat5-crimp-tools.jpg', 'image_alt': 'Representative cable and port dust covers', 'description': 'A small collection of reusable dust covers for unused bench ports. Verify port dimensions before use.'},
    {'name': 'Camera Privacy Slider', 'slug': 'camera-privacy-slider', 'maker': 'Blue Trestle Privacy', 'category': Product.Category.PRIVACY, 'price': '9.50', 'stock': 32, 'featured': True, 'image_url': 'marketplace/images/u2f-security-key.jpg', 'image_alt': 'Representative laptop camera privacy slider', 'description': 'A low-profile physical camera cover for laptops and webcams you own. Confirm thickness and adhesive compatibility.'},
    {'name': 'RFID Blocking Card Sleeve', 'slug': 'rfid-blocking-card-sleeve', 'maker': 'SafePort', 'category': Product.Category.PRIVACY, 'price': '12.00', 'stock': 28, 'featured': False, 'image_url': 'marketplace/images/u2f-security-key.jpg', 'image_alt': 'Representative RFID blocking sleeve', 'description': 'A representative RFID-shielding card sleeve. Verify supported card frequencies and keep the sleeve separate from access credentials.'},
    {'name': 'USB Data Blocker', 'slug': 'usb-data-blocker', 'maker': 'SafePort', 'category': Product.Category.PRIVACY, 'price': '18.00', 'stock': 19, 'featured': True, 'image_url': 'marketplace/images/u2f-security-key.jpg', 'image_alt': 'Representative USB power-only adapter', 'description': 'A representative USB data-blocking adapter for charging-owned devices on public power. Confirm USB-C or USB-A compatibility and charging power limits.'},
    {'name': 'RJ45 Loopback Adapter', 'slug': 'rj45-loopback-adapter', 'maker': 'Linecheck', 'category': Product.Category.DIAGNOSTICS, 'price': '14.50', 'stock': 25, 'featured': False, 'image_url': 'marketplace/images/cat5-crimp-tools.jpg', 'image_alt': 'Representative RJ45 network loopback adapter', 'description': 'A representative RJ45 loopback adapter for basic link tests on equipment you own or maintain. Verify interface pin routing.'},
    {'name': 'RJ11 Cable Tester', 'slug': 'rj11-cable-tester', 'maker': 'Linecheck', 'category': Product.Category.DIAGNOSTICS, 'price': '19.00', 'stock': 16, 'featured': False, 'image_url': 'marketplace/images/cat5-crimp-tools.jpg', 'image_alt': 'Representative telephone cable tester', 'description': 'A basic continuity tester for low-voltage voice and handset cables. Disconnect active telecom or PoE lines before testing.'},
    {'name': 'PoE Voltage Detector', 'slug': 'poe-voltage-detector', 'maker': 'Linecheck', 'category': Product.Category.DIAGNOSTICS, 'price': '34.00', 'stock': 13, 'featured': False, 'image_url': 'marketplace/images/cat5-crimp-tools.jpg', 'image_alt': 'Representative PoE voltage detector', 'description': 'A representative passive PoE presence detector for authorized lab cabling. Never assume detected voltage is safe; follow equipment ratings.'},
    {'name': 'Cable Length Tester', 'slug': 'cable-length-tester', 'maker': 'Linecheck', 'category': Product.Category.DIAGNOSTICS, 'price': '42.00', 'stock': 9, 'featured': False, 'image_url': 'marketplace/images/cat5-crimp-tools.jpg', 'image_alt': 'Representative cable length measurement tester', 'description': 'A bench cable identifier and approximate length tester for installed copper runs. Results vary with cable quality and termination.'},
    {'name': 'Network Punchdown Tool', 'slug': 'network-punchdown-tool', 'maker': 'Blue Trestle select', 'category': Product.Category.DIAGNOSTICS, 'price': '29.00', 'stock': 17, 'featured': False, 'image_url': 'marketplace/images/cat5-crimp-tools.jpg', 'image_alt': 'Representative network punchdown tool', 'description': 'A punchdown tool for authorized structured cabling. Verify blade type and termination block compatibility.'},
    {'name': 'Fiber Inspection Pen', 'slug': 'fiber-inspection-pen', 'maker': 'Linecheck', 'category': Product.Category.DIAGNOSTICS, 'price': '89.00', 'stock': 7, 'featured': False, 'image_url': 'marketplace/images/cat5-crimp-tools.jpg', 'image_alt': 'Representative fiber optic inspection tool', 'description': 'A representative visible fiber inspection pen for end-face checks. Never look into an active optical fiber.'},
    {'name': 'Shielded Patch Cable 1 m', 'slug': 'shielded-patch-cable-1m', 'maker': 'Blue Trestle select', 'category': Product.Category.DIAGNOSTICS, 'price': '16.50', 'stock': 24, 'featured': False, 'image_url': 'marketplace/images/cat5-crimp-tools.jpg', 'image_alt': 'Representative shielded network patch cable', 'description': 'A representative shielded 1-meter Ethernet patch lead. Confirm category, connector, grounding, and cable bend radius.'},
    {'name': 'Shielded Patch Cable 3 m', 'slug': 'shielded-patch-cable-3m', 'maker': 'Blue Trestle select', 'category': Product.Category.DIAGNOSTICS, 'price': '21.50', 'stock': 21, 'featured': False, 'image_url': 'marketplace/images/cat5-crimp-tools.jpg', 'image_alt': 'Representative shielded network patch cable', 'description': 'A representative shielded 3-meter Ethernet patch lead for controlled lab use. Verify PoE and equipment ratings.'},
    {'name': 'Ethernet Plug Boot Set', 'slug': 'ethernet-plug-boot-set', 'maker': 'Circuit Supply Co.', 'category': Product.Category.DIAGNOSTICS, 'price': '7.50', 'stock': 50, 'featured': False, 'image_url': 'marketplace/images/cat5-crimp-tools.jpg', 'image_alt': 'Representative RJ45 strain relief boots', 'description': 'Colored strain-relief boots for compatible RJ45 patch plugs. Verify plug style and boot dimensions.'},
    {'name': 'ESP32-S3 Mini Board', 'slug': 'esp32-s3-mini-board', 'maker': 'Espressif-compatible', 'category': Product.Category.IOT, 'price': '14.90', 'stock': 26, 'featured': True, 'image_url': 'marketplace/images/esp32-dev-board.jpg', 'image_alt': 'Representative ESP32-S3 mini development board', 'description': 'A representative ESP32-S3-class board for Wi-Fi, USB, and sensor prototypes. Verify exact revision and pinout before wiring.'},
    {'name': 'ESP32-C3 USB Board', 'slug': 'esp32-c3-usb-board', 'maker': 'Espressif-compatible', 'category': Product.Category.IOT, 'price': '11.50', 'stock': 29, 'featured': False, 'image_url': 'marketplace/images/esp32-wroom-module.jpg', 'image_alt': 'Representative ESP32-C3 USB development board', 'description': 'A compact representative ESP32-C3 board for local IoT prototypes. Confirm USB, antenna, and 3.3V pin compatibility.'},
    {'name': 'ESP32 Breadboard Kit', 'slug': 'esp32-breadboard-kit', 'maker': 'Benchcraft', 'category': Product.Category.IOT, 'price': '27.00', 'stock': 18, 'featured': True, 'image_url': 'marketplace/images/esp32-dev-board.jpg', 'image_alt': 'Representative ESP32, breadboard, and jumper kit', 'description': 'A representative kit for isolated embedded projects. It is not a complete assessment tool and exact included parts vary.'},
    {'name': 'ESP32 Sensor Bundle', 'slug': 'esp32-sensor-bundle', 'maker': 'Circuit Supply Co.', 'category': Product.Category.IOT, 'price': '31.00', 'stock': 15, 'featured': False, 'image_url': 'marketplace/images/esp32-dev-board.jpg', 'image_alt': 'Representative ESP32 sensor components', 'description': 'A starter sensor bundle for local environmental and motion experiments. Verify voltage and interfaces for each sensor.'},
    {'name': 'BME280 Sensor Breakout', 'slug': 'bme280-sensor-breakout', 'maker': 'Circuit Supply Co.', 'category': Product.Category.IOT, 'price': '12.50', 'stock': 30, 'featured': False, 'image_url': 'marketplace/images/esp32-dev-board.jpg', 'image_alt': 'Representative temperature pressure sensor breakout', 'description': 'A representative BME280-class environmental sensor. Confirm 3.3V or 5V I/O, I2C address, and library support.'},
    {'name': 'DHT22 Sensor Module', 'slug': 'dht22-sensor-module', 'maker': 'Circuit Supply Co.', 'category': Product.Category.IOT, 'price': '9.50', 'stock': 34, 'featured': False, 'image_url': 'marketplace/images/esp32-dev-board.jpg', 'image_alt': 'Representative temperature and humidity sensor', 'description': 'A representative DHT22 sensor module for bench monitoring. Add the pull-up and wire only as specified by the exact breakout.'},
    {'name': 'PIR Motion Sensor Module', 'slug': 'pir-motion-sensor-module', 'maker': 'Circuit Supply Co.', 'category': Product.Category.IOT, 'price': '7.90', 'stock': 38, 'featured': False, 'image_url': 'marketplace/images/esp32-dev-board.jpg', 'image_alt': 'Representative passive infrared sensor module', 'description': 'A passive infrared sensor for local occupancy experiments. Confirm output voltage and allow sensor warm-up time.'},
    {'name': 'Logic Analyzer 8 Channel', 'slug': 'logic-analyzer-8-channel', 'maker': 'Benchcraft', 'category': Product.Category.IOT, 'price': '24.00', 'stock': 12, 'featured': False, 'image_url': 'marketplace/images/electronics-workbench.jpg', 'image_alt': 'Representative 8-channel logic analyzer', 'description': 'A representative low-voltage logic analyzer for debugging owned prototypes. Confirm voltage limits and isolation before use.'},
    {'name': 'USB Serial Adapter 3.3V', 'slug': 'usb-serial-adapter-33v', 'maker': 'Circuit Supply Co.', 'category': Product.Category.IOT, 'price': '10.50', 'stock': 27, 'featured': False, 'image_url': 'marketplace/images/esp32-wroom-module.jpg', 'image_alt': 'Representative 3.3V USB serial adapter', 'description': 'A representative USB-UART adapter for embedded development. Verify logic voltage and cable pinout before connecting hardware.'},
    {'name': 'Breadboard 830 Tie Points', 'slug': 'breadboard-830-tie-points', 'maker': 'Circuit Supply Co.', 'category': Product.Category.IOT, 'price': '6.50', 'stock': 42, 'featured': False, 'image_url': 'marketplace/images/electronics-workbench.jpg', 'image_alt': 'Representative solderless breadboard', 'description': 'A standard solderless prototyping breadboard for low-voltage bench work. Review rail markings and power isolation.'},
    {'name': 'Premium Jumper Wire Set', 'slug': 'premium-jumper-wire-set', 'maker': 'Circuit Supply Co.', 'category': Product.Category.IOT, 'price': '8.90', 'stock': 45, 'featured': False, 'image_url': 'marketplace/images/electronics-workbench.jpg', 'image_alt': 'Representative jumper wire assortment', 'description': 'A representative mixed jumper lead set for breadboard prototypes. Check wire gauge and connector style.'},
    {'name': 'Fine Tip Soldering Iron', 'slug': 'fine-tip-soldering-iron', 'maker': 'Benchcraft', 'category': Product.Category.BENCH, 'price': '36.00', 'stock': 14, 'featured': False, 'image_url': 'marketplace/images/soldering-station.jpg', 'image_alt': 'Representative fine-tip soldering iron', 'description': 'A representative temperature-controlled fine-tip iron. Use ventilation and eye protection and confirm the exact tip and voltage.'},
    {'name': 'Helping Hands With Magnifier', 'slug': 'helping-hands-with-magnifier', 'maker': 'Benchcraft', 'category': Product.Category.BENCH, 'price': '28.50', 'stock': 20, 'featured': False, 'image_url': 'marketplace/images/electronics-workbench.jpg', 'image_alt': 'Representative soldering helping hands tool', 'description': 'A representative bench magnifier and fixture for electronics assembly. It may contain magnets; keep clear of magnetic media.'},
    {'name': 'ESD Work Mat', 'slug': 'esd-work-mat', 'maker': 'Benchcraft', 'category': Product.Category.BENCH, 'price': '32.00', 'stock': 17, 'featured': True, 'image_url': 'marketplace/images/electronics-workbench.jpg', 'image_alt': 'Representative ESD-safe electronics work mat', 'description': 'A representative grounded electronics work mat. Verify resistance, grounding hardware, and ESD procedure before handling sensitive equipment.'},
    {'name': 'Anti-Static Wrist Strap', 'slug': 'anti-static-wrist-strap', 'maker': 'Benchcraft', 'category': Product.Category.BENCH, 'price': '9.50', 'stock': 35, 'featured': False, 'image_url': 'marketplace/images/electronics-workbench.jpg', 'image_alt': 'Representative anti-static wrist strap', 'description': 'A removable ESD wrist strap for grounded bench work. Verify the resistor and grounding lead; never wear it while working on mains voltage.'},
    {'name': 'Precision Screwdriver Set', 'slug': 'precision-screwdriver-set', 'maker': 'Benchcraft', 'category': Product.Category.BENCH, 'price': '18.50', 'stock': 23, 'featured': False, 'image_url': 'marketplace/images/electronics-workbench.jpg', 'image_alt': 'Representative precision screwdriver set', 'description': 'A representative precision driver set for electronics housings. Use the exact fastener profile and avoid damaged or powered enclosures.'},
    {'name': 'Flush Wire Cutters', 'slug': 'flush-wire-cutters', 'maker': 'Benchcraft', 'category': Product.Category.BENCH, 'price': '15.00', 'stock': 26, 'featured': False, 'image_url': 'marketplace/images/electronics-workbench.jpg', 'image_alt': 'Representative flush wire cutters', 'description': 'Small electronics cutters for copper lead trimming. Wear eye protection and confirm the tool is rated for the wire size.'},
    {'name': 'Brass Wool Tip Cleaner', 'slug': 'brass-wool-tip-cleaner', 'maker': 'Circuit Supply Co.', 'category': Product.Category.BENCH, 'price': '5.50', 'stock': 48, 'featured': False, 'image_url': 'marketplace/images/soldering-station.jpg', 'image_alt': 'Representative soldering tip cleaning station', 'description': 'A brass-wool cleaner for hot soldering tips. Follow iron instructions and never use a wet sponge with a delicate tip unless approved.'},
    {'name': 'Solder Sucker Desolder Pump', 'slug': 'solder-sucker-desolder-pump', 'maker': 'Circuit Supply Co.', 'category': Product.Category.BENCH, 'price': '14.50', 'stock': 22, 'featured': False, 'image_url': 'marketplace/images/soldering-station.jpg', 'image_alt': 'Representative desoldering pump', 'description': 'A hand-operated solder removal pump for electronics repair. Wear eye protection and work with power removed.'},
    {'name': 'No-Clean Flux Pen', 'slug': 'no-clean-flux-pen', 'maker': 'Circuit Supply Co.', 'category': Product.Category.BENCH, 'price': '8.50', 'stock': 31, 'featured': False, 'image_url': 'marketplace/images/soldering-station.jpg', 'image_alt': 'Representative no-clean solder flux pen', 'description': 'A small flux applicator for compatible solder work. Use ventilation and verify residues are appropriate for the target assembly.'},
    {'name': 'Heat Shrink Tubing Kit', 'slug': 'heat-shrink-tubing-kit', 'maker': 'Circuit Supply Co.', 'category': Product.Category.BENCH, 'price': '12.50', 'stock': 33, 'featured': False, 'image_url': 'marketplace/images/electronics-workbench.jpg', 'image_alt': 'Representative heat shrink tubing assortment', 'description': 'An assorted low-voltage heat shrink kit. Confirm rated diameter, temperature, and insulation suitability before use.'},
    {'name': 'Multimeter Leads 10A', 'slug': 'multimeter-leads-10a', 'maker': 'Benchcraft', 'category': Product.Category.BENCH, 'price': '17.50', 'stock': 18, 'featured': False, 'image_url': 'marketplace/images/electronics-workbench.jpg', 'image_alt': 'Representative replacement multimeter test leads', 'description': 'Replacement test leads for compatible low-energy instruments. Verify connector fit and 10A fuse rating; never exceed the meter category.'},
]

LEGACY_REMOTE_IMAGE_FIXES = {
    'esp32-s3-iot-lab-board': {
        'image_url': 'marketplace/images/esp32-dev-board.jpg',
        'image_alt': 'Representative ESP32 development-board image; verify the exact S3 model and revision',
    },
    'fido2-usb-a-security-key': {
        'image_url': 'marketplace/images/fido2-security-key.png',
        'image_alt': 'Representative FIDO2 security-key image; verify the supplied USB-A model',
    },
    'fido2-usb-c-security-key': {
        'image_url': 'marketplace/images/fido2-security-key.png',
        'image_alt': 'Representative FIDO2 security-key image; verify the supplied USB-C model',
    },
}


class Command(BaseCommand):
    help = 'Load the Blue Trestle defensive security and electronics catalog.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset-demo',
            action='store_true',
            help='Delete retired demo-only products without order history. DEBUG must be enabled.',
        )

    def handle(self, *args, **options):
        if options['reset_demo']:
            if not settings.DEBUG:
                raise CommandError('--reset-demo is disabled when DEBUG is false.')
            Product.objects.filter(
                slug__in=RETIRED_DEMO_SLUGS,
                orderitem__isnull=True,
            ).delete()
        for product_data in PRODUCTS:
            Product.objects.get_or_create(slug=product_data['slug'], defaults=product_data)
        solder_wire_alt = next(
            product['image_alt'] for product in PRODUCTS if product['slug'] == 'lead-free-solder-wire'
        )
        Product.objects.filter(slug='lead-free-solder-wire').update(image_alt=solder_wire_alt)
        for slug, image_data in LEGACY_REMOTE_IMAGE_FIXES.items():
            product = Product.objects.filter(slug=slug).first()
            if product and product.image_url.startswith(('http://', 'https://')):
                Product.objects.filter(pk=product.pk).update(**image_data)
        products = {product.slug: product for product in Product.objects.filter(slug__in=[p['slug'] for p in PRODUCTS])}
        tutorials = [
            {
                'slug': 'esp32-room-climate-monitor',
                'title': 'Build a Local ESP32 Room Monitor',
                'summary': 'Read temperature and humidity on a breadboard, then view the readings locally over USB serial.',
                'introduction': 'A first embedded build that keeps data on the bench: no cloud account, remote access, or network scanning required.',
                'difficulty': ProjectTutorial.Difficulty.BEGINNER,
                'duration_minutes': 45,
                'image_path': 'marketplace/images/esp32-dev-board.jpg',
                'featured': True,
                'safety_note': 'Power the board from USB only while wiring. Check the exact sensor pinout and use 3.3V logic with the ESP32.',
                'steps': [
                    {'title': 'Gather the parts', 'body': 'Use an ESP32 dev board, a DHT22 temperature/humidity sensor, a breadboard, jumper wires, and a 10k ohm pull-up resistor for a bare sensor.'},
                    {'title': 'Wire with power disconnected', 'body': 'Connect sensor VCC to 3.3V, GND to GND, and DATA to GPIO 4. Add the 10k pull-up between DATA and 3.3V unless your sensor breakout already includes one. Verify the sensor pinout before connecting USB.'},
                    {'title': 'Prepare the development environment', 'body': 'Install Arduino IDE and the ESP32 board support package from Espressif. Add a maintained DHT sensor library, select the exact board variant, and compile its basic sensor example.'},
                    {'title': 'Read and sanity-check values', 'body': 'Upload the example and open Serial Monitor at the configured baud rate. Confirm temperature and humidity update at a steady interval; reseat wiring if readings are missing or implausible.'},
                    {'title': 'Document the build', 'body': 'Record the board revision, sensor model, pin mapping, library versions, and a photo of the working circuit so the project can be reproduced safely.'},
                ],
                'product_slugs': ['esp32-dev-board', 'temperature-controlled-soldering-station', 'electronics-workbench-starter-set'],
            },
            {
                'slug': 'make-and-test-a-cat5e-patch-cable',
                'title': 'Make and Test a Cat5e Patch Cable',
                'summary': 'Terminate a short patch lead, then verify every conductor with a cable tester.',
                'introduction': 'A practical networking bench project for your own home lab. Follow the connector manufacturer’s compatibility instructions; pass-through and standard plugs can require different tools.',
                'difficulty': ProjectTutorial.Difficulty.BEGINNER,
                'duration_minutes': 35,
                'image_path': 'marketplace/images/cat5-crimp-tools.jpg',
                'featured': True,
                'safety_note': 'Use eye protection when trimming conductors. This tutorial is for building and troubleshooting cables you own or are authorized to maintain.',
                'steps': [
                    {'title': 'Check cable and connector compatibility', 'body': 'Match the plug to the cable category, conductor type, gauge, and shield. Confirm the crimper is made for that exact plug style; Klein VDV226-110, for example, is for Klein Pass-Thru RJ45 plugs and is not for standard non-pass-through plugs.'},
                    {'title': 'Set a consistent wiring standard', 'body': 'Use T568B at both ends for a straight-through patch cable. From pin 1 to pin 8 the colors are white/orange, orange, white/green, blue, white/blue, green, white/brown, brown.'},
                    {'title': 'Prepare one end at a time', 'body': 'Cut the cable square, remove only enough jacket for the connector, untwist pairs as little as practical, and arrange the conductors in the chosen order. Trim to the connector maker’s specified length.'},
                    {'title': 'Crimp the plug', 'body': 'Insert conductors fully, confirm the jacket is captured by the strain relief, and complete one full ratchet cycle. For pass-through plugs, trim only with the compatible flush-cut mechanism.'},
                    {'title': 'Terminate and test the other end', 'body': 'Repeat the same pin order on the second end. Use a wire-map tester to check for opens, shorts, reversals, or crossed pairs before connecting the lead to network equipment.'},
                ],
                'product_slugs': ['cat5e-cat6-passthrough-crimper', 'ethernet-cable-link-tester'],
            },
            {
                'slug': 'protect-an-account-with-a-security-key',
                'title': 'Protect an Account with a Security Key',
                'summary': 'Register a FIDO2 key, verify recovery, and test a second sign-in before relying on it.',
                'introduction': 'Hardware-backed sign-in is useful only when the account and browser support it and recovery is planned. Practice with an account you control.',
                'difficulty': ProjectTutorial.Difficulty.BEGINNER,
                'duration_minutes': 20,
                'image_path': 'marketplace/images/fido2-security-key.png',
                'featured': False,
                'safety_note': 'Use only accounts you own or administer. Keep recovery codes private and store a backup key separately.',
                'steps': [
                    {'title': 'Confirm service support', 'body': 'Check the account provider’s current security-key instructions and verify the key connector fits your device. Some services require a PIN, NFC, or a specific browser.'},
                    {'title': 'Secure account recovery first', 'body': 'Review recovery email and phone settings, generate recovery codes if offered, and save them in a private, secure place before changing sign-in methods.'},
                    {'title': 'Register the key', 'body': 'Open the account’s security settings, choose the hardware security-key option, and follow the provider’s registration prompts. Do not share the key PIN or recovery codes.'},
                    {'title': 'Test a fresh sign-in', 'body': 'Sign out and sign back in using the new key. Confirm the provider recognizes it and that your recovery path still works before removing any older method.'},
                    {'title': 'Add a backup', 'body': 'Where the service permits, register a second compatible key and store it separately. Review the account’s recovery options periodically.'},
                ],
                'product_slugs': ['fido2-usb-security-key', 'u2f-usb-security-key'],
            },
            {
                'slug': 'esp32-microdrone-telemetry-add-on',
                'title': 'ESP32 Telemetry Add-on for a Prop-Guarded Microdrone',
                'summary': 'Add a read-only telemetry logger to an existing, manually piloted microdrone.',
                'introduction': 'This is an add-on tutorial, not a complete drone kit. It assumes you already have a compatible prop-guarded microdrone and a documented manual flight-control stack. The ESP32 only records telemetry and never stabilizes, navigates, or controls the aircraft.',
                'difficulty': ProjectTutorial.Difficulty.INTERMEDIATE,
                'duration_minutes': 120,
                'image_path': 'marketplace/images/esp32-dev-board.jpg',
                'featured': False,
                'safety_note': 'Use a prop-guarded micro frame, remove propellers during bench work, charge the battery with a compatible supervised charger, and fly manually in a permitted, clear, netted test area. Check local aviation rules first. Do not add a payload, autonomous navigation, or control links to this telemetry project.',
                'steps': [
                    {'title': 'Gather prerequisites and plan the safe build', 'body': 'This tutorial does not include a drone BOM. You must already have a prop-guarded micro frame, matched motors and ESC, a documented flight controller, a compatible pilot radio and receiver, a correctly specified battery and charger, and a regulated supply for the ESP32. Check local model-aircraft and indoor-flight rules before beginning.'},
                    {'title': 'Assemble the flight stack by its manual', 'body': 'With the battery disconnected and propellers removed, assemble the frame and install the matched motors, ESC, receiver, and flight controller exactly as their manufacturers specify. Keep motor power wiring separate from low-voltage telemetry wiring.'},
                    {'title': 'Verify manual control and failsafe first', 'body': 'Follow the flight-controller documentation to configure the pilot radio, arm/disarm behavior, and signal-loss failsafe. Test without propellers and confirm the craft disarms when commanded and on receiver loss before adding the ESP32.'},
                    {'title': 'Mount the ESP32 as a logger only', 'body': 'Secure the ESP32 so it cannot touch propellers or conductive frame parts. Power it from a correctly rated regulated supply; never connect the battery directly to a 3.3V pin. Use only a documented read-only telemetry output from the flight controller, and do not connect ESP32 pins to motor or ESC control lines.'},
                    {'title': 'Check telemetry on the bench', 'body': 'Keep the propellers off. Use the flight-controller vendor documentation to select its telemetry output and serial settings. Confirm the ESP32 can log basic status such as battery voltage or link state without transmitting commands back to the controller.'},
                    {'title': 'Conduct a restrained hover test', 'body': 'Reinstall propellers only after the bench checks pass. Use a clear, permitted, netted indoor test space, a spotter, and direct line of sight. Keep the first hover brief and low; disarm immediately if control, telemetry, temperature, or battery behavior is unexpected.'},
                    {'title': 'Document and inspect', 'body': 'Record frame, flight-controller, firmware, battery, regulator, and ESP32 revisions. Disconnect the battery after each test and inspect prop guards, fasteners, wiring strain relief, and battery condition before the next flight.'},
                ],
                'product_slugs': ['esp32-dev-board', 'electronics-workbench-starter-set'],
            },
        ]
        legacy_drone = ProjectTutorial.objects.filter(
            slug='prop-guarded-esp32-telemetry-microdrone'
        ).first()
        drone_defaults = next(
            tutorial_data for tutorial_data in tutorials
            if tutorial_data['slug'] == 'esp32-microdrone-telemetry-add-on'
        )
        if legacy_drone and not ProjectTutorial.objects.filter(slug=drone_defaults['slug']).exists():
            legacy_drone.slug = drone_defaults['slug']
            for field, value in drone_defaults.items():
                if field != 'product_slugs':
                    setattr(legacy_drone, field, value)
            legacy_drone.save()
            legacy_drone.products.set([
                products[slug] for slug in drone_defaults['product_slugs']
            ])
        elif legacy_drone:
            legacy_drone.delete()
        for tutorial_data in tutorials:
            product_slugs = tutorial_data.pop('product_slugs')
            tutorial, created = ProjectTutorial.objects.get_or_create(
                slug=tutorial_data['slug'], defaults=tutorial_data
            )
            if created:
                tutorial.products.set([products[slug] for slug in product_slugs])
        self.stdout.write(self.style.SUCCESS(f'Loaded {len(PRODUCTS)} Blue Trestle products.'))