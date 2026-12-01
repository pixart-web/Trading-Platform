import Foundation
import Security
let service = "pt.pocketalpha.desktop.journal.v1"
let query: [String: Any] = [kSecClass as String: kSecClassGenericPassword,
    kSecAttrService as String: service, kSecAttrAccount as String: NSUserName(),
    kSecReturnData as String: true, kSecMatchLimit as String: kSecMatchLimitOne]
var result: CFTypeRef?
let status = SecItemCopyMatching(query as CFDictionary, &result)
if status == errSecSuccess, let data = result as? Data {
    print(data.base64EncodedString())
} else if status == errSecItemNotFound {
    var data = Data(count: 32)
    let generated = data.withUnsafeMutableBytes { SecRandomCopyBytes(kSecRandomDefault, 32, $0.baseAddress!) }
    guard generated == errSecSuccess else { exit(2) }
    let item: [String: Any] = [kSecClass as String: kSecClassGenericPassword,
        kSecAttrService as String: service, kSecAttrAccount as String: NSUserName(),
        kSecValueData as String: data, kSecAttrAccessible as String: kSecAttrAccessibleWhenUnlockedThisDeviceOnly]
    guard SecItemAdd(item as CFDictionary, nil) == errSecSuccess else { exit(3) }
    print(data.base64EncodedString())
} else { exit(4) }
