// SPDX-License-Identifier: MIT
// Pre-render Fedora’s square day and night images with the same Qt reader as Plasma.
#include <QColorSpace>
#include <QCoreApplication>
#include <QImageReader>
#include <QImageWriter>
#include <cstdio>

int main(int argc, char **argv)
{
    QCoreApplication app(argc, argv);
    if (argc != 4)
        return 2;
    const int side = QString::fromLocal8Bit(argv[2]).toInt();
    QImageReader reader(QString::fromLocal8Bit(argv[1]));
    reader.setAutoTransform(true);
    const QSize original = reader.size();
    if (side < 1 || original.width() != original.height() || side > original.width())
        return 3;
    // Match Plasma's PreserveAspectCrop request for a square source.
    reader.setScaledSize(QSize(side, side));
    const QImage wanted = reader.read();
    if (wanted.isNull() || wanted.size() != QSize(side, side))
        return 4;
    QImageWriter writer(QString::fromLocal8Bit(argv[3]), "png");
    if (!writer.write(wanted))
        return 5;
    const QImage check(QString::fromLocal8Bit(argv[3]));
    if (check.colorSpace() != wanted.colorSpace()
        || check.convertToFormat(QImage::Format_ARGB32) != wanted.convertToFormat(QImage::Format_ARGB32))
        return 6;
    std::printf("%s %d x %d RGBA and colour space match\n", argv[3], side, side);
}
