#include <QGuiApplication>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQuickWindow>
#include <QProcess>
#include <QTimer>
#include <QJsonDocument>
#include <QDir>
#include <QImage>
#include <QClipboard>
#include <QMimeData>
#include <QTemporaryDir>
#include <QImageReader>

class Bridge : public QObject {
    Q_OBJECT
    QProcess worker;
    QTemporaryDir previews;
    int sequence=0;
public:
    Bridge() {
        connect(&worker,&QProcess::finished,this,[this](int code,QProcess::ExitStatus status){
            auto data=QJsonDocument::fromJson(worker.readAllStandardOutput());
            if(code || status!=QProcess::NormalExit || !data.isObject()){
                qWarning()<<worker.readAllStandardError();
                emit failure();
            }else emit result(data.toVariant());
        });
        connect(&worker,&QProcess::errorOccurred,this,[this](QProcess::ProcessError err){
            if(err==QProcess::FailedToStart) emit failure();
        });
    }
    Q_INVOKABLE QVariantMap logoInput(QUrl file) {
        QImage image;
        if (file.isEmpty()) {
            auto mime=QGuiApplication::clipboard()->mimeData();
            if (!mime) return {};
            if (mime->hasImage()) image=QGuiApplication::clipboard()->image();
            else if (mime->hasUrls() && !mime->urls().isEmpty() && mime->urls().first().isLocalFile())
                file=mime->urls().first();
            else if (mime->hasText()) return {{"text", mime->text()}};
        }
        if (file.isLocalFile()) {
            QImageReader reader(file.toLocalFile());
            reader.setAutoTransform(true);
            image=reader.read();
        }
        if (image.isNull() || !previews.isValid()) return {};
        if (image.width()>1024 || image.height()>1024)
            image=image.scaled(1024,1024,Qt::KeepAspectRatio,Qt::SmoothTransformation);
        QString path=previews.filePath(QString::number(++sequence)+".png");
        if (!image.save(path)) return {};
        return {{"image",QUrl::fromLocalFile(path).toString()}};
    }
    Q_INVOKABLE void run(QString action,QVariantMap values) {
        if(worker.state()!=QProcess::NotRunning) return;
        worker.start("/usr/bin/python3",{QCoreApplication::applicationDirPath()+"/settings.py",
                      action,QString::fromUtf8(QJsonDocument::fromVariant(values).toJson(QJsonDocument::Compact))});
    }
signals:
    void result(QVariant data);
    void failure();
};

int main(int argc,char **argv){
    QGuiApplication app(argc,argv);
    app.setDesktopFileName("meadow-settings");
    app.setApplicationName("Meadow Settings");
    Bridge bridge;
    QQmlApplicationEngine engine;
    engine.rootContext()->setContextProperty("backend",&bridge);
    engine.load(QUrl::fromLocalFile(app.applicationDirPath()+"/Settings.qml"));
    if(engine.rootObjects().isEmpty())return 1;
    auto window=qobject_cast<QQuickWindow*>(engine.rootObjects().first());
    if(app.arguments().size()==3 && app.arguments()[1]=="--preview" && app.platformName()=="offscreen"){
        QTimer::singleShot(850,window,[window,&app](){
            for(int i=0;i<window->property("pageCount").toInt();i++){
                window->setProperty("page",i);
                QCoreApplication::processEvents();
                window->grabWindow().save(app.arguments()[2]+QString::number(i)+".png");
            }
            app.exit(window->property("ready").toBool()?0:1);
        });
    }
    return app.exec();
}
#include "bridge.moc"
