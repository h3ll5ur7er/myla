# Vietnamese: one plural form, so a select only for the exact 0.

cancel = Hủy

files_deleted = { $n ->
    [0] Không có tệp nào bị xóa
   *[other] Đã xóa { $n } tệp
}

invited = { $name } đã mời bạn đến bữa tiệc của mình

-app = tệp

report = Báo cáo { -app } { DATETIME($when, dateStyle: "long", timeStyle: "short") }: { NUMBER($size, maximumFractionDigits: 1) } MB, hạng { $place }

language = Tiếng Việt ({ $tag })

colour_scheme = Bảng phối màu
