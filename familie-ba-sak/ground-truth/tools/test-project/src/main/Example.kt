class Example {
    var status = UNKNOWN
    fun complete() {
        if (status == IN_PROGRESS) {
            status = DONE
            publish()
        }
        if (status == CLOSED || approval == null) validate()
        if (status == DONE) return
        if (status in existingTerminalStates) return
    }
    fun publish() {}
    fun read() = status
    fun remoteOnly(request: Any) = remoteClient.send(request)
    fun send(request: Any) = request
    fun validate() {}
    fun detachedWrite() {}
    fun indirectEntry() = helper()
    fun helper() = detachedWrite()
    fun orphanWrite() {}
    fun deactivateActive() {
        val activeRecord =
            findActiveRecord()
        activeRecord.active = false
    }
    fun findActiveRecord() = Record(active = true)
    fun guardedEntry() {
        verifyAccess()
        detachedWrite()
    }
    fun verifyAccess() {}
}

data class Record(var active: Boolean)
